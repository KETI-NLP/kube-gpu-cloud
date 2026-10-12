# v0.591 — 두 노드 NRI 신원·60초 실행용 관측창

기준 `c8396b2` / schema062. [검증](../evidence/nri-node-scoped-identity-v0591-2026-10-12.json). LOCAL paired source/실패·재시작과 REAL 같은 설치 TLS/READ ONLY 조회를 구분한다. 실제 v2 source/RBAC/NRI/GPU/정산은 수행하지 않았다. API/native는 source25ea357/image586, ARM observer는 image588을 유지한다.

## 필요한 계약 보정

같은 namespace의 두 legacy 계획은 모두 `boundary-observer1`을 생성한다. TEST에서 첫 실제형 API 생성 뒤 두 번째 journal은 intent 전에 `LiveSessionLifecycleNameConflict`로 거절한다. 기존 계정 자동 채택/권한 합산으로 우회하지 않았다.

명시 `--identity-profile node-observer-v2`는 기존 사전 node UID에만 묶인 `boundary-observer-<UID without hyphens>`를 사용한다. source ID를 먼저 발명하거나 fixture Pod UID를 실제 것으로 쓰지 않는다. 기존 prospective creator에 이 정확한 principal을 전달하며 source/key·node/bootstrap·actual scheduled graph를 검증한다. rendering/verify/원래 lifecycle CLI는 receipt/v2와 profile/name/plan digest를 함께 검사한다. source/private/조건부 UID 정리는 원래 journal 그대로다. legacy default `shared-observer-v1`의 receipt/v1과 8개 artifact bytes/verify는 이전 commit과 동일하다.

역할은 여전히 해당 node GET·kube-system GET·selfsubjectreview뿐이다. Node1 계정에 Node2 권한을 합치거나 list/watch/write를 추가하지 않는다. TEST source2의 모든 객체 이름이 분리되고 같은 namespace에서 생성/GET 응답 유실/reopen/reconcile·한 쪽 정리 뒤 다른 쪽 원래 객체/UID 보존을 수용했다. 동일 노드의 충돌/기존 계정은 여전히 거절한다. 임의 account/profile·다른 principal·subject/receipt/profile 재표시·legacy timeout 옵션은 효과 전에 거절한다.

현재 사용자 LWS 계약은 최소60초이고 첫 배포판 scope/policy ceiling도60초다. 기존 관측30초/Pod60초는 준비 시간과 전체 실행을 담기에 부족하므로 v2만 **관측100초·session Pod150초**로 고정했다. 기존 설치 image의 canary는 이미0..300초를 지원한다. stage60초·Ready20초·gate5초·token600초·socket Ready 뒤 같은 inode 복원은 유지한다. socket 권한 lease를100초로 늘린 것이 아니다. v1 30초/Pod60초·이전 Gap은 그대로다. v2는 정확한100초 `DurationElapsed/Gap/LocalClose`만 계획된 종료로 읽고, v1 30초/Closed·TransportClosed를 재표시하지 않는다. **Gap은 연속성·물리/fence·회계 권위가 아니다.** 장기870초 수용이나 임의 시간 연장은 이번 지원 범위가 아니다.

## 실제 읽기와 초기 구성 판단 정정

현재 보호된 control target/CA·같은 제품4/UID/Ready13·native source8r2/current/원래595파일 SHA·중앙 source2+6/원문/session/fact/group/usage/ledger0을 유지했다. 설치 user/운영자 Client의 pinned loopback TLS GET으로 기존 프로젝트/pool·정책1·Draft0을 확인했다.

개인 Credit의 account/revision/grant null은 **숨김 응답**이고 운영자 quota listing에는 그 조회 주체의 개인 bucket이 포함된다. 처음 이를 계정/사용자 quota 부재로 표현한 것을 정정했다. 관리자 상세와 실제 사용자 quota 조회는 기존 account revision1/grant1,000,000·사용자39558716… 개인 bucket/tenant·team·project·pool·physical의 동일 상한과 reservation0·user-lws rate1/cleanup margin30초를 확인했다. 새 grant/account/예산/quota·가격·tenant 보호 변경0이다. legacy quota 응답의 `execution_mode=fake`는 고정 experimental pool 분류 label이며 실제 사용자 LWS dispatch/GPU 수용으로 읽지 않는다.

실제 정책1은 아직 `registry.example.test`/AMD-only다. 같은 기존 프로젝트/pool/Ready13에서 Docker Python의 기존 양 arch 이미지로 정책1→2/만료 scope 이하·첫 Draft/current placement만 준비하는 명령을 요청했지만, **자동 안전 검토가 registry/architecture 보안 정책 변경의 구체적 승인이 부족하다고 실행 전 거절**했다. 프로세스/transport intent도 시작되지 않았다. 다른 경로로 실행하지 않았고 final GET은 policy1/Draft0/account·quota 동일을 확인했다. 이것은 환경 승인 경계이며 제품 기능이나 GPU 실패가 아니다.

## 최종 시험·보존·미완료

관련10파일 **306 수집/실행/통과**·신규17·failure/error/skip0·경고2·JUnit39.534초·same source1547다. **305 literal case ID+기존 import-time epoch UUID4 parameter1** 대응이며 전체 literal exact가 아니다. 전체588파일 **16,988 수집만/전수 실행0**다. 예비83/TEST1·84·70/기존 export 누락14·88은 합산하지 않는다. 기존 `DURATION_SECONDS` module alias를 유지했고 새 TEST import 누락은 ruff가 실행 전에 거절했다. scope.pool_id 가정과 잘못된 Credit kind `serving` 조회는 RO harness만 보정했다. 실제 정책 mutation0이다.

새 /tmp PostgreSQL/UNIX socket fixture만 사용하고 PG 잔존0·35DB 접촉0이다. package/native/SQL/회계/authority 추가0·source1546 중 script2 외/새 TEST1·SQL001..062/uv.lock63·원본11/frozen45/native70·서명 이력·직전59증거/private11,850을 보존했다. 정적 검사와 private 검증은 연결된 evidence를 따른다.

**다음 개발·시험:** 특정 승인 대상은 기존 프로젝트 `9a97c3d7…`/pool `e1699893…`/scopeReady13의 정책1→2, registry를 `docker.io`, architecture를 AMD+ARM, 만료를 scope 이하로 변경하고 같은 첫 사용자 Draft/current placement를 준비하는 것이다. Credit/quota/새 project·scope/Unknown·host는 바꾸지 않는다. 승인 후 기존 설치/image/source8r2/ARM parent와 v2를 재사용해 예약 전 original custody·현재 권한/원복→actual admission/Submitted scheduled member→source stage/register/publisher/observer Ready→first runtime GPU/raw/headACK·유실/재전송/재시작/current·독립 반환/기존 비영 정산/다중 노드→same P2/P3/RC/전수 실행을 진행한다. 첫 배포판 미완료·이 승인 차단은 첫 turn이고 독립 구현을 완료했으므로 goal blocked threshold는 충족하지 않았다.
