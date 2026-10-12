# v0.594 — catalog 현재 의존성 검사를 첫 예약 앞으로 연결

기준 `b3bd557` / schema062. [직전 실제 등록·권한 차단](official-user-serving-foundation-v0593.md), [검증](../evidence/user-serving-catalog-pre-reservation-v0594-2026-10-12.json), [최신 상태](status.md). 새 권한 승인 없이 독립적으로 가능한 필수 first-admission 결함 보정이다. catalog RBAC10 설치 요청을 재발행하거나 다른 경로로 우회하지 않았다.

## 실제 원인과 구현

v593의 같은 설치는 policy2/Draft1/placement generation1/profile expected Reserved2다. 제품4·Ready13 scope11·원래 source8revision2/595SHA는 유지되지만, 실제 API/worker route SA의 catalog dependency GET은403이다. 기존 `scripts/admit_user_serving.py`는 budget preview와 placement 등록/active만 확인한 뒤 관리자 자격으로 webhook을 읽고 **reserve→prepare**를 실행했다. 관리자 GET 성공은 catalog 자체 자격의 GET 성공이 아니다. 이 권한 누락은 prepare에서 드러나므로 known denied 실행에도 불필요한 첫 예약을 만들 수 있었다.

기존 `operator.check_user_serving_placement`의 **읽기 전용·비구속 endpoint**를 budget/placement 조회 다음, webhook·reserve 앞에 연결했다. 새 endpoint·DTO·state/권위·회계·권한·보존 DB/SQL은 추가하지 않았다. 기존 transcript의 exclusive private/fsync 방식으로 요청 revision/generation intent와 성공 관측을 기록한다. 알려진 로컬 `ServingScopeUnavailable`/`UserServingPlacementUnavailable` 두 code만 기존 안전 진단 목록에 추가했다. 원격 message·미지 code·token은 출력하지 않는다.

현재 deployment/profile ID·deployment revision·placement generation·expected Reserved revision과 `placement_dependencies_observed=True`를 대조한다. 숫자는 bool과 구분한다. `reservation_created/execution_enabled/admission_authorized=False`를 유지한다. 403/404·current drift·현재 인가 철회·잘못된 generation·응답 유실은 첫 reserve intent·hold·NetworkPolicy PATCH 전에 중단한다. 동일 output 재시작은 기존 O_EXCL 거절이며 자동 GET 재시도/새 mutation key/자동 환불을 만들지 않는다.

성공 관측은 **cache/lease/admission/allocation/fence 권위가 아니다**. 기존 원자 reserve·prepare·worker/native는 각 현재 권한·policy/hash·generation/UID·quota/Credit·expiry를 다시 심사한다. GET 검사와 reserve 사이의 경쟁을 전역 fence로 주장하지 않는다. LWS CREATE/DELETE 권한, first runtime·GPU 성공이나 전체 반환을 이 GET으로 확인했다고 표시하지 않는다. 기존 start30초는 reserve 이후에 시작하며 임의 연장/기한 해제·Unknown 보정은 없다.

## 로컬 실패·경쟁·재시작 시험

신규16 TEST는 fresh /tmp PostgreSQL/API와 합성 cluster에서 catalog 자체 GET403/404·불변 central/holds/quota·reserve/network write0·동일 transcript 재시작 거절, 관측 ID/revision/generation/expected revision·bool·false authority flag 변조, GET 응답 유실, positive 관측 뒤 prepare 시점 Node UID drift를 다룬다. 늦은 drift에서는 기존 심사가 거절하고 이미 생긴 Held를 유지하며 새 group/usage를 만들지 않는다. 기존 CAS·현재 owner 철회·예산 Unknown 경쟁·NetworkPolicy 경합/응답 유실·첫30초·worker at-most-once·별도 CLI/TLS도 관련 회귀에 포함한다.

최초 focused는 **77 실행 중34 통과/43 실패**였다. 기존 TEST의 Client→TestClient 어댑터가 `request.url.path`만 전달해 새 GET의 `generation` query를 버렸다. 실제 API의 동일 요청은503까지 도달했다. TEST 전송을 원래 path+query로 보정했고 서버 query/인가/placement 검증은 완화하지 않았다. namespace UID drift의 기대도 webhook보다 앞선 placement stage/409로만 옮겼다. 원래 실패·소스 보정 중의 예비 실행은 최종 통과 수에 합산하지 않는다. 최종 동일 소스/JUnit·수집 대응과 전체 **수집만**의 수는 연결된 evidence를 따른다.

## 실제 시험 수준과 현재 미완료

최종 동일 source1547의 관련8파일 **178 수집/실행/통과**, 신규16·literal collection/JUnit exact·failure/error/skip0·경고2다. 전체588파일 **17,006은 수집만/전수 실행0**이다. 초기 related178도135pass/43fail로 종료했으며 query/format 보정 중 source drift·예비24pass와 함께 최종에 합산하지 않았다. 모든 로컬 PostgreSQL은 새 /tmp fixture만 사용·종료/제거했고 원래 시험 핸들의 terminal을 확인했다. design/OpenAPI/CRI descriptor/ruff/format/명시 package-base·silent imports의 변경 script1 mypy/diff 정적7검사가 통과했으며 코드 전체 mypy 통과를 뜻하지 않는다. 새 증거 private56참조를 대조했다.

같은 제품 API Pod UID/image의 기존 pinned TLS·기존 operator/user 토큰으로 **검토한 `check`/`check_placement` 함수의 정확한 source**만 메모리에 전달했다. 새 파일/패키지 설치가 아니며 wrapper는 GET-only 메서드 하나만 제공해 reserve/기동 메서드를 노출하지 않았다. actual gate는503 `ServingScopeUnavailable`, intent1·성공 관측0·원래 Draft1 전후 동일·mutation0으로 거절됐다. package/image source25ea357/v586과 개발594 helper를 구분한다.

기존 current reader와 gp_api native TLS `REPEATABLE READ READ ONLY`로 제품4/Secret/PVC/DB UID·Ready13 scope11·source8r2/595SHA·중앙 raw/archive/session/fact/group/usage/settlement/ledger0을 재확인했다. 새 token 발급/issuer 변경·RBAC 요청/생성·host/native/NRI/GPU·SQL DML/Unknown 해제·보존35DB 접촉은0이다. 과거 source/Unknown을 새 프로젝트로 우회하지 않았다. native70·SQL/lock63·원본11/frozen45/서명·직전62증거/private12,146을 보존했다.

다음 P1-O1/O2/O3는 v593과 같은 **canonical catalog RBAC10 특정 승인**이다. 승인 뒤 기존 준비 plan을 현재 owner/scope/dependency/consumer 검사로 실행하고 실제 own GET/SSAR/placement-check를 수용한다. 기존 policy/Draft/placement/image/source/parent는 재생성하지 않는다. 이후 수정된 operator-side admission 도구와 예약 전 fresh original custody/조건부 원복→actual Submitted/scheduled member·node-observer-v2 publisher/observer Ready→first GPU/raw/headACK·유실/재전송/재시작/current·독립 반환/기존 비영 정산·다중 노드→같은 설치 P2/P3/RC/고정 소스 전수다. **첫 배포판 미완료**, 같은 승인 차단의 두 번째 turn이며 독립 필수 결함 보정을 진행해 blocked threshold가 아니다.
