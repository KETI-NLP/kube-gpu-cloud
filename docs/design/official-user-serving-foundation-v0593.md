# v0.593 — 같은 설치의 공식 사용자 정책·Draft·배치 실제 등록

기준 `4d6c1c8` / schema062. [검증](../evidence/official-user-serving-foundation-v0593-2026-10-12.json), [최신 상태](status.md). 이전 정책 변경 승인 대기는 이번 사용자 승인으로 해소했다. 실제 제품은 source25ea357/image586, ARM observer는 image588이다. 개발593의 CLI 설명/회귀 시험 변경을 제품 이미지에 설치했다고 표시하지 않는다.

## 실제 완료와 기존 계약

같은 v580 제품 namespace·원래 API/worker4·Secret/PVC/DB Pod·node UID/boot/helper와 Ready13 scope11 객체를 확인했다. 기존 installed `gpuctl`의 별도 운영자/사용자 자격과 pinned TLS/loopback 경로로 다음 **세 mutation**을 수행했다.

- 기존 project9a97/pool e169의 policy CAS1→2: registry `docker.io`, architecture AMD+ARM, 만료를 같은 scope `2026-10-12T13:42:52.153424Z` 이하로 제한했다. 다른 정책 ceiling·Credit/quota/가격/tenant/Unknown은 변경하지 않았다.
- 같은 사용자의 첫 two-node CUDA 프로그램 Draft1을 만들었다. 기존 승인된 immutable Python 이미지/argv·60초/각1GPU·1CPU·1Gi를 사용했다. Draft/배치 metadata는 실제 CUDA 성공이나 추론 결과가 아니다.
- 같은 Draft/profile의 placement generation1을 등록했다. 현재 policy/plan hash·scope namespace/SA/Queue/baseline/quota/LimitRange·두 node/runtimeClass UID를 고정했다. 최종 owner GET은 Draft1·policy2·placement1을 확인했다.

원래 최초 요청/key/실패는 private 불변 자료로 보존했다. 정책·Draft를 재생성하거나 예산을 다시 설정하지 않았다. reserve/prepare/route/start/worker dispatch·native/NRI/source epoch·GPU·SQL DML/보존35DB 접촉은0이다. 기존 중앙 usage/release·원장·Credit와 현재 권한/CAS/멱등성/불변 이력/원자 회계·감사는 변경하지 않았다.

## revision 세 가지를 구분한다

`placement-publish --revision`은 **registry generation**(처음0)이다. JSON의 `profile.revision`은 준비할 **Reserved deployment revision**이다. 현재 Draft1이면2, 이미 Reserved이면 그 현재 revision을 사용한다. `placement-check --revision`은 **현재 deployment revision**(이번 Draft1), `--generation`은 게시된 placement generation1이다. 현재 Draft에서 expected Reserved revision을 계산하는 것은 예약이나 미래 실행 권한 발행이 아니다.

최초 payload가 profile revision1이라 공식 API가 `UserServingPlacementScopeMismatch`/409로 원자 거절했다. placements GET 빈 목록과 원래 Draft1/policy2를 확인하고, 별도 보정 요청/key로 같은 profile의 revision2만 게시했다. 이전 실패 body/key를 덮거나 성공한 정책/Draft POST를 반복하지 않았다. CLI 도움말과 runbook에 세 revision을 명시했다. 새로운 DTO/검증 완화/준비 자동화 도구를 만들지 않았다.

신규 TEST2는 실제 local PostgreSQL·loopback API·별도 CLI 프로세스로 profile1/3 거절 시 durable 상태와 cluster I/O 불변, profile2 게시·동일 key replay·Draft1 dependency GET을 확인한다. publication/check가 workloads/reservation/hold/group을 만들지 않는 것도 검증했다. 기존 현재 권한 철회·CAS·응답 유실·경쟁·재시작 시험을 함께 실행했다. 합성 cluster 양성은 실제 권위가 아니다.

## 실제 차단 원인과 정확한 미완료

placement 등록은 성공했지만 `placement-check`는 `ServingScopeUnavailable`/503이다. 같은 user GET preflight의 quota/Credit positive preview도 **비구속**이며 이 실패를 우회하는 admission receipt가 아니다.

실제 API와 user-serving-worker의 기존 projected 자격으로 SSR2를 확인했다. 둘의 subject는 같은 product namespace의 `gpu-platform-route`이며, 지정 dependency GET10씩 **총20=403**, SSAR10씩 총20으로 권한 누락을 재현했다. 운영자 자체 GET에서는 객체 UID가 존재한다. node 전원/H200/Rancher owner 문제가 아니며 관리자 kubeconfig를 API에 복사하지 않는다. scope-worker/executor의 권한도 이 route SA의 권한이 아니다.

기존 `render_release_pilot_route_rbac.py`의 resource-budget/runtimeClass GET-only canonical v2와 `serving_catalog_scope_access.py`를 사용해 **같은 owner-reconcile receipt/Ready13/11UID/API·worker full spec/route SA/dependency**의 계획10개를 준비했다. 직접 apply·다른 installer·임의 DB 변경이나 신규 정책을 추가하지 않았다. `execute` 요청은 자동 검토가 **정확한 영속 RBAC10 대상/권한 승인 부재로 프로세스 생성 전에 거절**했다. execute intent/receipt 없음·RBAC POST/DELETE0을 확인하고 우회하지 않았다. 예전 kube-system GET-only 두 객체 승인이나 이번 정책 변경 승인을 이 다른 권한 묶음으로 확대 해석하지 않는다.

재개에 필요한 대상은 같은 `gpu-platform-pilot-release-v0580:gpu-platform-route`, scope `b64558a2-0b06-48d0-9136-7c24c40ddbaf`의 canonical RBAC10이다. 실행 namespace의 LWS get/create/delete·Pod/StatefulSet read·NetworkPolicy list·지정 workload SA/quota/LimitRange get, 지정 DNS/controller4/node2/Queue/RuntimeClass/webhook2 GET이다. Secret read/Pod exec/node patch/RBAC write·cluster-wide create를 해당 SA에 부여하지 않는다. 호스트/GPU/DB PVC·제품 spec/Secret·예산/Unknown은 바꾸지 않는다. 권한을 설치한 뒤에도 actual allocation/fence/반환 증거가 생기는 것은 아니다.

## 자격·전송·정리의 실패 기록

과거 private 예시의 evidence basename 오류는 원격 실행 전에 거절됐다. 긴 Python 소스를 exec argv에 넣은 요청은 Rancher nginx URI414로 **원격 프로세스 전** 거절됐다. 작은 bootstrap과 보호된 stdin으로 바꾸되 원래 keys/profile을 유지했다. 제품의 일반 CLI 호출 계약은 바꾸지 않았다.

기존1h access token 만료로 첫 whoami401·mutation intent0이었다. 동일 시험키를 이용한 갱신은 자동 검토가 처음 거절했다. 읽기 전용 조사로 정확한 원본 key의 SHA/0600·공식 renderer 생성 코드·v581/v583의 같은 시험 issuer/key/kid/subject/audience 1h 갱신 기록을 확인했다. 그 **동일 갱신**을 근거와 함께 재검토한 뒤 허용받아 수행했다. 다른 자격/경로를 이용해 거절을 우회하지 않았다. 외부/production OIDC 선택·권한/issuer/JWKS 변경0이며 토큰 값은 private0600/stdin/임시 devshm에서만 사용·출력/커밋하지 않았다.

owner DB snapshot용 원래 API/DB UID 고정 loopback→exec stdio→같은 DB5432 **TLS bytes passthrough**를 임시 사용했다. TLS termination/원격 listener/SQL 재시도0·gp_serving_scope_worker/verify-full 유지다. Conda pidfd 부재와 sandbox PID namespace에서의 종료 시도는 signal0이었다. 같은 원래 실행 환경에서 devsafe pidfd/argv/uid 검사 후 자기 relay에만 SIGTERM을 보내 terminal0·process 부재·listener refused를 확인했다. 사용자/remote/GPU signal0·이전 relay/proxy 자료는 보존했다.

## 시험·보존·다음 티켓

최종 동일 source1547의 **12파일/239 수집·실행·통과**다. 서로 겹치지 않는188+51 cohort, literal collection/JUnit exact·failure/error/skip0·경고 각각2(두 실행 합계4)다. 전체588파일 **16,990은 수집만/전수 실행0**이다. 새 /tmp UNIX socket PostgreSQL fixture만 사용·모두 종료/제거·35DB 접촉0이다. SQL001..062/uv.lock63·원본11/frozen45/native70·서명 이력·직전61증거/private12,018을 보존했다. 기존 source1547 중 CLI 설명/TEST2파일 외 불변·신규 제품 파일0이다.

제품4/Secret/PVC/DB UID·Ready13 scope11·source8revision2/current·원래595파일 SHA·중앙 raw/archive/session/fact/group/usage/settlement/ledger0을 전후 유지했다. design/OpenAPI/CRI descriptor/ruff/format/diff 정적6검사는 통과했다. 새 증거 private128참조와 source1547을 대조했다. 과거 두 pilot/Unknown을 해제·환불하거나 새 project로 우회하지 않았다. **첫 배포판 미완료**다.

다음 **P1-O1/O2/O3**는 위 특정 catalog RBAC10 승인 후 이미 준비한 원래 plan을 current 재검사로 실행→실제 own-credential GET/SSAR/placement-check 수용이다. 새 Draft/policy/image/host/source/parent 준비를 반복하지 않는다. 그 뒤 예약 전 fresh original custody·조건부 원복→actual Submitted/scheduled member·node-observer-v2 publisher/observer Ready→first runtime GPU/raw/headACK·유실/재전송/재시작/current·독립 반환/기존 비영 정산·다중 노드→같은 설치 P2/P3/RC/전수 실행이다. 이전 정책 승인 차단은 해소됐고 새로운 RBAC 승인 차단은 첫 turn·독립 진척이 있어 blocked threshold가 아니다.
