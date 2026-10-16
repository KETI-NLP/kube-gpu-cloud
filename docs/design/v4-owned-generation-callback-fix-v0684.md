# v0.684 — V4 실제 선언 거절과 소유 callback 결함 보정

기준 `e06e94f` / schema062. 실제 제품은 source `cf9b2d3` / image680이고 보정 코드는 LOCAL에만 있다. [검증 증거](../evidence/v4-owned-generation-callback-fix-v0684-2026-10-17.json). 첫 팀 배포판은 미완료다.

## 실제 시도와 안전한 종료

현재 같은 사용자/cluster/system namespace·Spark node UID/boot·원래 helper/DS·설치750/import33·driver580.178.04/kernel7.0.0-1019-nvidia의 module SHA/build-id/srcversion·정확한 공개 typed hook8개·원래 bpffs receipt를 읽기 전용으로 대조했다. 기존 승인 hostPID·AppArmor Unconfined·SYS_CHROOT/SYS_PTRACE/SYS_ADMIN·RO host root/RW platform parent 조합과 같은 전용 deny-all 정책이다. 새 mount/RBAC/driver/OS/source/key/epoch 변경0이다.

V4 예정 범위는34hook/102pin/136trace FD다. 설치된 모듈만 사용했고 개발 module overlay는 없다. 원래 actor.start가 반환한 뒤 describe-pins가 거절돼 원래 선언/known receipt를 얻지 못했다. 이후 pin 승인·owner 상실 단계·자기16KiB NO_MAP/import 진단·사용자 GPU는 호출되지 않았다. 예정 객체 수를 실제102pin/복구 성공으로 쓰지 않는다. 실제 actor는 private 예외 원인을 보존하지 않으므로 최초 내부 오류 지점을 stderr의 상위 거절만으로 단정하지 않는다.

원래 exec의 terminal1을 확인한 뒤 같은 원래 token/closed role102개에 해당하는 original/quarantine204이름이 없고 원래 mount/inode가 보존됨을 RO helper에서 확인했다. Pod/정책은 현재 권한·알려진 UID 조건으로 정리하고 후속 부재를 확인했다. 원문/설치물을 지우거나 observer/빈 map을 채택·재시작하지 않았다. 이 부재 확인은 cleanup 증거이지 GPU 반환/fence가 아니다.

## 확정된 LOCAL 결함과 수정

실제 `RMRetirementTrace`/부모 `RMGenerationTrace`는 callback을 `os_blocks.current`와 `locks.current`에 보유하며 aggregate `current`는 없다. V4 pin 선언은 잘못된 aggregate 속성을 참조했다. 기존 TEST 세대 대역만 그 속성을 제공해 차이를 가렸다. 실제 constructor의 속성 계약을 확인하고 TEST를 소유 trace 인터페이스에 맞췄다. non-threaded TEST UVM factory도 실제 release trace 타입과 맞춰 pin exact-type 검증을 우회하지 않았다.

충실한 non-threaded 재현은 원래 `_original`의 aggregate 접근에서 AttributeError, threaded 재현은 원래 actor의 fail-closed 거절이었다. 두 red 실패를 보존했다. 수정은 graph callback을 원래 OS/RW 두 소유 trace와 대조하는 한 경계에 한정한다. fallback·새 callback/authority·guard 삭제·pin shape/최대 크기/기존 V1~V3 wire·bytecode 변경은 없다. 새6개는 두 경로의 native 인터페이스와 OS/RW callback 각각의 foreign/missing 거절·pin 효과0·GPU claim0을 검증한다.

## 실패·중간 시험 구분

최초 사전 비교는 설치 전 조건을 이미 존재하는 prefix에 적용해 로컬 비교에서 거절했다. 전체 기존 parent inventory 동일성으로 바로잡았다. 실제 Pod는 Running/Ready/restart0였으나 Kubernetes의 readOnly=false 기본값 생략을 처음 비교식이 거절했다. 동일 원래 UID를 정규화하여 재검사했으며 CREATE는 반복하지 않았다. cleanup RO code의 sys import 누락은 DELETE 전에 수정했다. 예비 TEST 삽입/정적 오류·중간 기록 파일 이름 충돌도 보존하고 실제 효과 재시도로 해석하지 않는다.

처음 old-source 관련 시험과 중간 green은 실제 수정/TEST factory 정렬이 필요해 식별한 원래 pytest PID에 SIGINT를 보냈다. 관찰 timeout 때문에 재시작한 것이 아니다. 최초 red는 TEST UVM exact-type 거절이 먼저였으며 이를 확정된 속성 재현으로 보고하지 않는다. 정렬 후 red2와 집중 green7 결과는 최종 관련 합계에 더하지 않는다.

## 최종 회귀·제품 경계

관련16파일 **631 수집/631 실행/631 통과·신규6**·경고2·실패/오류/skip0·collection/JUnit exact다. source1689 전후 SHA 일치·변경5/기존1684 불변·전체 프로젝트 수집/실행0이다. 현재 권한/원래 signed S1·응답 유실/재시작·pin/actor/RO 복구·기존 V1~V3와 native graph/history 회귀를 포함하되 kernel/중앙의 긍정은 LOCAL TEST다.

실제 제품680의 파일은 원래 수용 source SHA로 다시 대조했다. 로컬 보정 SHA를 배포된 것으로 오비교하지 않는다. 제품4 Ready/restart0·같은 사용자 API TLS·원래 Secret/DB/PVC UID·ExecutionUnknown/rev6/예약active·Unknown180µC/Credit held180/차단·source0/report없음/releasefalse를 보존했다. 정상 API의 DB 조회는 있으나 agent 수동 SQL/migrate/35DB 접촉0이다. 기존 SQL001..062/uv.lock/원본11/동결45·서명/native/dump·v681/v683 private SHA와 oldGap도 보존한다.

보정은 아직 실제 후보/ARM capsule에 재공급하지 않았다. 실제102pin·owner-loss RO 복구·사용자 S1/GPU·전체 target/물리 반환/fence/중앙 비영 정산·P2 전체/P3/RC는 미수용이다. 기존 RM USER-only release 거절은 유지한다.

LOCAL 최종 JUnit의 가장 느린5개 사례와 소요 시간은 검증 증거의 `tests.LOCAL_related_slowest_cases`에 그대로 남긴다. 특히 새 비스레드 signed S1/전체102pin 회귀가 장시간 실행됐으며 같은 원래 PID/세션의 CPU·I/O 진행을 확인하면서 종료까지 보존했다. 집중/관련 pytest 두 실행이 개발 호스트에서 병행된 결과이고 실제 GPU 지연·배포 성능 수용 근거는 아니다. 관찰 timeout을 실패/종료로 간주하거나 이 시험을 생략·축소하지 않았다.

다음 **P1-O3/R2:** 보정 source를 고정해 공식 후보/전체 ARM capsule을 공급하고 같은 승인 범위에서 실제 V4 선언·pin/owner 상실을 다시 검증한다. 구 설치물 덮어쓰기/개인 overlay·과거 Gap 소급0이다. shared/exporter-peer/preexisting/pool/deferred/firmware 완전성·원래 end/fence/전체 host FD-VMA→같은 실제 user GPU/raw/archive/headACK/current→기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다.
