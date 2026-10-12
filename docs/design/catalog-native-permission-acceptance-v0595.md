# v0.595 — catalog RBAC10 실제 설치·native 최소 읽기 권한 수용

기준 `0164168` / schema062. [승인된 정확한 catalog 범위](official-user-serving-foundation-v0593.md), [예약 전 gate](user-serving-catalog-pre-reservation-v0594.md), [검증](../evidence/catalog-native-permission-acceptance-v0595-2026-10-12.json), [현재 상태](status.md). 사용자의 명시 RBAC10 승인이 도착해 이전 세 연속 승인 대기 차단을 해소했다. 목표 도구의 현재 상태는 **active**다. 이번은 기존 계약의 실제 공급/수용이며 새 제품 코드·endpoint·SQL·회계기 구현0이다.

## 같은 원래 plan의 설치와 실제 consumer 검증

원래 v593 prepared plan SHA `b827324f6ee1a5a5278d2cc9a678bdae16293204141e1eb2aa5ac0ad72468433`와 owner/Ready13 scope11·route SA·dependency UID·API/user-worker full spec을 재검사했다. 기존 `serving_catalog_scope_access`의 내구 intent/create/grant/receipt를 사용해 **POST10/DELETE0**, 같은 journal 재개 **POST0/DELETE0**·현재 검사·별도 역사 receipt 검증을 수용했다. 원래 준비물을 재생성하거나 다른 계정/프로젝트로 우회하지 않았다. 추가한 RBAC은 보존한다.

실제 API와 user-worker의 자체 projected route 자격으로 native TLS **SSR2·dependency GET20=200·SSAR20**을 확인했다. 지정 scope LWS create/delete는 허용되지만 Secret read·Pod exec·Node patch·다른 scope LWS·RuntimeClass list/write·다른 Queue·RBAC write는 거절된다. 관리자 GET을 자체 자격 성공으로 대체하지 않았다.

설치된 `gpuctl`/기존 토큰/pinned TLS로 같은 policy2·Draft1·placement generation1/profile expected Reserved2·Credit account1M/revision1·quota6·Ready13을 재확인했다. 기존 non-binding placement-check는 **실제 성공**, `placement_dependencies_observed=true`, expected Reserved2·reservation/execution/admission false다. 이 읽기 성공은 예약/실행 허가나 allocation/fence 권위가 아니며 reserve/prepare/worker/native의 현재 재심사는 유지한다.

## native executor의 기존 GET-only 계약 연결

첫 예약 전에 실제 scope `agent-execution` 자격을 확인하니 자기 StatefulSet GET과 지정 RuntimeClass GET 두 항목이 거절됐다. 기존 [v564 최소 member-graph 계약](runtime-member-reads-mofed-metadata-v0564.md)과 승인된 독립 설치/검증 범위를 대조했고 안전 검토가 이 공급을 허용했다. 새로운 광역 정책 대신 기존 renderer `--member-graph-only`와 같은 installer/owner journal을 재사용했다.

Role/Binding·ClusterRole/Binding **4객체 POST4/DELETE0**는 자기 namespace StatefulSet **GET만**과 지정 `gpu-platform-scoped` RuntimeClass **GET만** 부여한다. 현재 재개 POST0/DELETE0·역사 verify·실제 SSR1/SSAR13(허용3/거절10)을 수용했다. StatefulSet list/watch/create/다른 namespace, RuntimeClass list/create/다른 이름, Secret GET, Pod create/exec는 계속 거절된다. 실제 namespace2/RuntimeClass1/Node2의 **GET5=200·원래 UID 일치**도 확인했다. native의 원래 권한과 추가 GET2를 구분하며 scope LWS 실행이나 물리 반환으로 해석하지 않는다.

마지막 GET5/올바른 `pods`+`subresource=exec` SSAR13 검사 자체는 성공 JSON을 출력했지만, 임시 wrapper가 토큰 파일 변수 `path`를 GET-loop 변수로 덮어 **finally 정리 exit1**로 끝났다. 원래 실패 로그/terminal을 보존했다. 검사/TokenRequest/권한 설치를 재실행하지 않고, 같은 API Pod UID에서 정확한 task-owned 0600 leaf 하나의 SA UID·JWT 신원·시간·inode·SHA를 대조해 삭제하고 부재를 확인했다(**별도 정리 exit0**). 이를 원래 wrapper 성공으로 표시하지 않는다. 삭제 대상은 임시 토큰 leaf 하나뿐이며 원문/PVC/source/key/다른 자격은 보존했다.

## 시험·보존·미완료와 다음 구현

관련5파일 **150 수집/실행/통과**, literal collection/JUnit exact·failure/error/skip0·경고2·source1547 전후 불변이다. 새 /tmp PostgreSQL fixture만 사용했고 모두 제거·보존35DB 접촉0이다. 신규 TEST0·코드 변화0이며 기존 journal 응답 유실/재개·현재 권한 철회·UID/spec 경쟁·부분 생성·CAS/비구속 gate·Unknown/중앙 회계 회귀를 실행했다. 이번 전수 수집/실행0, 직전 동일 소스588파일 **17,006 수집만**을 보존하며 전체 통과로 보고하지 않는다.

같은 제품4/Secret/PVC/DB UID·Ready13 scope11·source8revision2/current/원래595파일 SHA·node boot/helper·중앙 raw/session/fact/group/usage/settlement/ledger0·기존 Unknown hold180은 유지된다. API/worker **image586/source25ea357**, ARM observer588/현재 host prefix/parent를 다시 공급하지 않았다. native DB TLS는 READ ONLY이며 DB DML·reserve/prepare/route/start·사용자 LWS·host/native/NRI/GPU 변경0이다. SQL/lock63·원본11·frozen45·native70·서명 원문·직전63증거/private12,202 참조를 검증해 보존했다. 자기 로컬 TLS byte relay만 원래 pidfd로 종료/terminal0/listener 부재를 확인했다. 기존 relay 검증 wrapper의 `preliminary_stop_errors` 문구는 v593에서 상속된 역사 진단이며 이번 오류가 아니므로 새 종료 증거에서 분리했다.

다음 **P1-O1/O2/O3**는 같은 설치·Draft·scope·source8r2·image·host/parent를 재사용해 **fresh original 실행 수명/FD custody와 실패 원복을 예약 전에 준비**하는 것이다. 닫힌 v569/v575 actor/FD를 채택하거나 미래 Pod UID/CID·과거 Start를 발명하지 않는다. 이어 수정된 operator admission→actual Submitted/scheduled member→node-observer-v2 publisher/observer Ready를 첫 runtime Create/Start 전에 연결→실제 GPU/raw/headACK·응답 유실/재전송/재시작/current·독립 반환/기존 비영 usage/release·원장/Credit 정산·다중 노드다. 그 뒤 같은 설치 P2 사용자/자격/복구→P3 fault/backup/restore/RC와 고정 소스 전수 실행이다. 권한 공급 완료를 다시 다음 티켓으로 반복하지 않으며 같은 승인 범위는 재질의하지 않는다. **첫 배포판은 미완료**다.
