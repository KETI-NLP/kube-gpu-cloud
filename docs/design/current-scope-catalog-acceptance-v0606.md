# v0.606 — 유효 scope 복구·승인 RBAC10과 같은 Draft의 현재 배치 수용

기준 `c144ed2` / schema062. [검증](../evidence/current-scope-catalog-acceptance-v0606-2026-10-12.json), [최신 상태](status.md), [명시 승인된 권한](official-user-serving-foundation-v0593.md). 제품은 image586/source25ea357이며 개발606을 새 제품 이미지 설치로 표시하지 않는다. 실제 공급이 끝난 v604 NRI 이미지2는 재빌드·재공급하지 않았다.

## 실제 수용

원래 catalog10은 v595에서 설치됐다. 이번 현재 GET10에서는 원래 UID/spec8이 남아 있고, 만료 namespace 소속2는 부재였다. 옛 namespace를 재생성하거나 옛 Ready13을 실행 권위로 재사용하지 않았다. 이전 scope `b64558a2-0b06-48d0-9136-7c24c40ddbaf`는 Absent152 그대로다.

동일 프로젝트 `9a97c3d7-2537-47b0-9505-8c240b89cbbf`, 같은 두 노드와 원래 자원/격리 계약을 공식 API로 새 immutable scope에 연결했다. TTL은 API 상한24시간 이내의23시간이고 실제 GPU 실행 상한60초는 늘리지 않았다. 사용자 Secret/PVC 참조 추가·새 project·Credit/quota 변경·Unknown 우회는 없다.

| 항목 | 현재 실제 값 |
| --- | --- |
| 새 scope | `4a152776-7237-4e03-893a-318079c5c487`, Ready/revision5 |
| 실행 namespace | `gpu-platform-p-9a97c3d7-4a1527767237`, UID `f14d968d-5b20-43d1-993f-8c9bdcf92ad9` |
| 만료 | `2026-10-13T13:22:04.999225Z` |
| 사용자 정책 | 같은 allowlist/ceiling, CAS2→3 |
| 기존 Draft | `220a9ff9-5ffd-4b08-8e34-dab7c6e0fed2`, Draft/revision1 유지 |
| 기존 placement | 같은 profile `cabf2de9-ac7e-467e-b7ff-859a76bc520f`, generation1→2; expected Reserved revision2 |

첫 Apply는 scope-worker에 광역 CREATE 권한이 없어 namespace CreateRejected/Failed3으로 종료됐다. 실패·CreateIssued 이력을 보존하고 원래 Deployment UID/full spec/RV CAS로 scope-worker만 잠시0으로 내렸다. 같은 scope의 공식 Reconcile4와 `run_release_pilot_scope_operator.py` exact owner 경로를 사용해 GET14/POST11/DELETE0, Done/Ready5·역사 receipt 검증을 수용했다. 직접 SQL·별도 생성기·worker 광역 CREATE 부여는 없다.

같은 공식 owner 검사를 거친 worker-access4는 해당 scope의 지정 이름 GET/DELETE만 부여한다. 원래 scope-worker Deployment를 CAS로1에 복원했고 원래 전체 spec/Ready·image586을 재확인했다. 정상 교체된 Pod UID는 `52a39d2c-df9d-4795-82ba-26a86030f6d6`이며 옛 Pod 보존이나 GPU 반환으로 표시하지 않는다.

승인된 동일 route SA/동일 canonical v2 권한을 새 namespace UID·Queue 이름에 연결해 `serving_catalog_scope_access.py`의 current owner/DB/dependency/consumer 검사·내구 intent/UID journal로 RBAC10을 설치했다. POST10/DELETE0, 같은 journal 재개 POST0/DELETE0, 역사 verify가 통과했다. 권한 비교는 새 namespace/Queue 이름만 정규화하며 Secret read·Pod exec·Node patch·RBAC write를 해당 SA에 추가하지 않았다. 옛 잔여 grant8은 이번에 삭제하지 않았다.

실제 API와 user-serving-worker의 **자체 projected 자격**으로 SSR2, dependency GET32=200, SSAR20을 수용했다. 새 scope LWS create/delete는 허용되고 다른 namespace·Secret·Pod exec·Node patch·RuntimeClass list/create·다른 Queue·RBAC write는 거절된다. 실제 LWS 실행이 아니라 권한 검사다.

기존 Draft의 불변 계획은 policy와 별도로 재검증되므로 새 Draft를 만들지 않았다. 정책2→3은 만료와 정책 revision만 바꾸고, placement1→2는 현재 scope 객체 UID/정책 SHA/수명을 공식 CAS로 연결했다. 실제 dependency-check와 사용자 preflight의 정책·quota·Credit 적합성을 확인했다. 모두 admission_authorized/reservation_created/execution_enabled=false이며 예약을 생성하지 않는다. Credit account revision1·available1M/held0와 quota 예약0은 그대로다.

## 실패·종료·증거 경계

owner wrapper의 첫 권한 검사 keyword 오류는 patch/relay/DB 전에 거절됐다. 정확한 기존 함수 인자로 보정했다. 첫 권한 비교는 namespace 이름 정규화 누락으로 render 후·권한/DB 효과 전에 거절됐다. 완료한 동일 renderer 산출물을 검증해 재사용하고 Queue뿐 아니라 namespace도 비교했다. 최초 실패 파일을 덮거나 실패한 Apply를 성공으로 표시하지 않는다.

자기 API port-forward와 loopback→API exec→DB TLS bytes relay는 모두 원래 Popen의 terminal을 확인해 종료했다. 외부 listener/자격 회전·민감 자격 목적지 변경은 없다. 첫 worker Pod와 task-owned 로컬 relay만 종료됐으며 사용자/GPU process signal은 없다. 원문·key·image·PVC와 과거 scope/실패/서명 이력은 보존한다.

최종 managed DB `gp_api` verify-full native TLS의 REPEATABLE READ READ ONLY에서 새 Ready5/옛 Absent152와 관측·group·usage·settlement·원장0을 확인했다. 이는 **이 신규 설치의 중앙 상태**이며 별도 pilot의 과거 Unknown이 해제됐다는 뜻이 아니다. 제품4 Deployment full spec/UID·image586·원래 Secret/PVC/API·DB Pod·node UID/boot/helper와 기존 native source8r2/current/host SHA를 재확인했다. source8의 기존 선언을 새 scope의 allocation/fence 권위로 자동 채택하지 않았다.

최종 같은 source1563 관련8파일 **197 수집/실행/통과**·failure/error/skip0·경고2·신규0·JUnit566.175초다. 수집 node ID와 실제 JUnit case197이 정확히 일치하고 source map도 전후 동일하다. 보존35DB는 사용하지 않고 새 `/tmp` PostgreSQL fixture의 종료·정리를 확인했다. SQL001..062/uv.lock63·원본11/frozen45/native70·서명 이력·직전74증거를 보존했다. design/OpenAPI/CRI descriptor/diff·비밀/참조 검증은 연결 JSON에 기록한다. 제품/TEST 변경·새 endpoint/SQL/회계기0이다. 이번 전수 수집/실행0이며 전체596파일17,291은 이전 동일 소스의 **수집만**이다.

## 다음 필수 개발·시험

P1-O1/O2/O3: 이번 Ready5/policy3/placement2/같은 Draft와 이미 공급한 최신 이미지2를 재사용한다. 새 executor UID의 기존 GET-only member-graph 계약과 native source8의 scope/정책 선언을 현재 CAS·원래 키/원문/이력 보존으로 연결한다. 옛 source current·빈 ACK·현재 SSAR/placement를 실제 allocation/fence/물리 반환으로 승격하지 않는다.

live publisher4×2의 actual current/UID journal과 v603 direct-parent를 v600 순서에 연결한다. 예약 전 전체 원복 준비 후 **한 fresh original 수명**에서 reserve→actual scheduled member→paired published/live Ready→checked whole/Create/Start/GPU→독립 allocation/반환·기존 비영 중앙 정산을 수용한다. closed FD 채택·마친 scope/RBAC/image 준비 반복·같은 승인 재질의는 하지 않는다. 실제 raw/head/ACK 유실·재전송·재시작/current·다중 노드→같은 설치 P2 공식 API/CLI/worker/자격/복구→P3 장애/backup/restore/runbook/RC·고정 소스 전수 실행 순서다. 실제 GPU·정산과 첫 배포판은 미완료다.
