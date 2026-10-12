# v0.611 — 실제 scheduled member에서 기존 source·NRI·publisher 준비 연결

기준 `64d814b` / schema062. UTC 증거일 2026-10-12, 한국 날짜 2026-10-13이다. [검증](../evidence/scheduled-observer-preparation-v0611-2026-10-12.json). 첫 배포판 전체 P1→P2→P3 목표를 유지하며 LOCAL/TEST 준비 양성으로 실제 GPU·독립 정산 수용을 대신하지 않는다.

## 구현과 순서

`scripts/runtime_scheduled_observer_factory.py`는 기존 실제 owner group·Pod·LWS/namespace/node GET과 original admission의 `bound-route.json`/`route-response.json`을 대조한다. 동일 deployment/group/attempt/runtime·manifest SHA·프로젝트/tenant·namespace/Pod UID·node boot의 Scheduled graph만 기존 `prepare_prospective_registration`에 전달한다. Pending/빈 CID는 물리 미할당이나 fence 증거가 아니다. 실제 단일 frame 실행 전 캡처될 관측만 선언하고 과거 callback 누락을 backfill하지 않는다.

현재 대상/HostImpact·이미지·native API/CA/namespace/node transport는 예약 전 `preflight`에서 읽는다. 이미 verified인 transport도 초기화 표시를 재설정하지 않고 같은 실제 current snapshot을 두 번 다시 읽는다. 아직 unverified인 transport는 기존 최초 verify를 사용한다. preflight 자체가 host lease나 실행 권한은 아니다. config/client/CA/product pin 변경은 거절한다.

member가 실제로 scheduled된 뒤 FIRST-only private source2/key2·독립 opaque token2와 기존 NRI plan7·publisher plan4·SQLite journal을 준비한다. issuer/provider·native source8/epoch와는 별개다. signing key는 기존 승인 system namespace source stage에만 있고 publisher에는 자기 source token/public registration/CA만 전달한다. 새 native source/회계기/endpoint/SQL은 만들지 않는다. 부분 local 실패에서는 key/raw/plan과 열린 local journal을 `factory.retained`에 유지하고 새 source/key로 재구성하지 않는다.

source 등록은 기존 `ObservationClient.register`의 current admin/tenant·CAS0·같은 멱등 operation·불변 등록/원자 감사 경로를 그대로 사용한다. private request/key/token을 검증하고 fsync된 exclusive intent 뒤 한 번 POST한다. commit 후 응답 유실은 **같은 request/등록/epoch/token/key의 기존 중앙 operation replay**로 명시적으로 복구한다. 새로운 source 생성이나 Kubernetes CREATE 재시도가 아니다. 정상 receipt만으로 현재성이나 물리 권위를 주장하지 않는다. 다음 클러스터 효과 전에 기존 source-only catalog GET의 현재 credential 인증을 재확인하므로 source 철회/회전 후 과거 receipt로 진행하지 않는다.

`scripts/runtime_paired_observation_prepare.py`는 기존 `OriginalServingSequence` observer port의 preflight/prepare/ready 계약에 연결한다. `prepare`는 한 번만 원래 graph에 node2를 준비하고 `advance_once(uid)`가 명시적으로 다음 하나의 등록/관측/게시 transition을 실행한다:

`같은 실제 group/member → source 등록/current → 기존 NRI 객체6 → stage terminal/accepted → observer 생성/live Ready → initialized 원문 검사 → publisher4 → 기존 paired central raw/head/ACK/current Ready`

Ready는 읽기 전용이며 등록/CREATE/flush/ACK를 숨겨 발행하지 않는다. 정상 stage/observer 대기와 실패/Unknown을 구분한다. NRI POST 응답을 모르면 원래 lifecycle의 Unknown 규칙대로 보존하고 UID를 추정·채택·재POST하지 않는다. 응답의 원래 UID는 있고 current GET만 유실된 경우에만 기존 GET-only reconcile을 사용한다. publisher는 기존 exact marker/UID journal readback으로 복구한다. 등록 replay와 두 종류의 Kubernetes 복구를 혼동하지 않는다.

현재 graph/project/tenant/deadline을 각 준비/효과 전후 다시 확인하고 최종 Ready는 기존 `serving_observation_ready`를 사용한다. original NRI journal·`RuntimeReadyFilesReader`·`ObserverOutboxReader`·`LivePublisherLink`를 그대로 연결한다. 기존 실제 source/raw/ACK 현재성·native 권한·독립 allocation/fence·중앙 usage/release·원장/Credit를 대체하는 새 상태 권위나 회계는 없다.

정리는 현재 정리 주체와 원래 UID/RV·기존 journal 규칙만 사용한다. publisher 정리 뒤 NRI 정리로 진행하며 raw/key/source를 삭제·자동 revoke하지 않는다. 원래 native 원복과 NRI socket recovery는 기존 독립 절차로 먼저 확인해야 한다. 사용자 group의 현재 Ready나 deadline을 CPU 객체 정리의 추가 전제로 삼지 않는다. API404/Pod 종료/관측 누락/fixture/ACK/정상 close를 GPU 물리 반환이나 refund로 해석하지 않는다.

## 실제 수준·시험·다음

최종 같은 source1577 관련9파일 **304 수집/실행/통과**·신규17·fail/error/skip0·경고2·JUnit256.581초다. literal ID303 일치·기존 recovery epoch UUID4 TEST1은 collection/실행에서 다르게 생성된 한 매개변수의 함수·UUID4 형식·case 수를 별도 확인했다. 전체602파일 **17,406 수집만/전수 실행0**이다. 초기 verified transport 재초기화·fixture 과거 POST 이력/삽입 위치·잘못된 audit 테이블 기대를 보정했으며 초기8fail/5pass·2fail/11pass·1fail/14pass 및 예비302/303 통과(source drift)는 최종에 합산하지 않았다. 생산 권한/CAS/불변 이력 guard 완화0이다. 새 /tmp PG 제거·35DB 접촉0·기존 source1574·SQL/lock63·원본11/frozen45/native70·서명/직전79증거 보존이다.

실제 cluster/제품/노드·helper와 같은 Ready5/policy3/placement2/Draft1·dependency/예산은 GET-only 확인했다. 이 증분은 실제 source 등록·NRI·publisher·native main·user LWS·GPU·독립 반환·비영 정산·host/RBAC/NP/Secret 변경0이다. source8/managed 중앙0과 설치 이미지의 이전 수용은 이전 증거이며 이번 새 실행으로 표시하지 않는다. 테스트의 실제 새 /tmp PostgreSQL/API 등록·같은 operation replay/감사·철회 거절과 local SQLite를 TEST Kubernetes/host/paired Ready 양성에서 분리한다. 최종 시험 수·수집/실행·원본 보존·오류는 연결 증거와 최신 status를 따른다. 35DB를 시작/migrate하거나 Unknown/hold/slot을 수동 해제하지 않았다.

다음은 이 factory/explicit advance/readonly Ready를 공식 v610 직접 부모·v600 admission에 실제 연결한다. 예약 전 whole original 수명·실패 원복을 준비하고 같은 current scope/Draft/source8/권한/이미지2에서 한 fresh actual member/NRI source/paired Ready→whole/Create/Start/GPU→독립 반환/기존 비영 중앙 정산을 수행한다. 실제 raw/headACK 유실/재전송/재시작/current·다중 노드→같은 설치 P2 API/CLI/worker/자격/복구→P3 장애/backup/restore/runbook/RC·고정소스 전수다. 완료한 공급/권한/standalone 준비 수용을 반복하지 않는다. 첫 배포판은 미완료다.
