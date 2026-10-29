# v0.444 — owner 유실 뒤 이미 committed된 allocation 종료 원문 복구

후속 v0.829의 [명시적 prefix 운반](committed-open-prefix-transport.md)은 같은 RO 복구기에 `--committed-prefix`를 연결한다. 아래 **기본 Close-only 계약은 유지**하며, 새 flag로 운반한 Open/관측을 missing Close·물리 반환/정산으로 승격하지 않는다. [검증](../evidence/committed-open-prefix-transport-2026-10-29.json).

기준 `df85abbf12935d5924393ea78abf5aaf5f672e2b`/개발444/schema062.
[status](status.md)/[검증](../evidence/runtime-allocation-raw-recovery-v0444-2026-10-08.json).
실제 제품435/node capsule436은 보존 이력이며 이 증분에서 actual 환경에 접속하지 않았다.

## 해결 범위와 해결하지 않은 범위

원래 Close가 signed native journal에 commit됐지만 transport AllocationSnapshot/outbox 복사 전에 owner가 사라질 수 있다.
기존 publisher 복구는 runtime 복원과 private native key·binary·bundle 검사를 요구하여 보존 원문만의 재전송을 막았다.
이 경로를 **새 종료 사실 발행**과 분리했다. original bootstrap/public key로 native journal을 읽기 전용 검증하고,
이미 committed된 원문만 원래 source outbox에 복사한다. native private key와 runtime binary/bundle은 읽거나 재생성하지 않는다.

Open만 있거나 Close의 commit이 불확실하면 source write 없이 거절한다. deadline·owner/PID/cgroup/Pod 부재로 종료 시각을 만들지 않는다.
whole-owner loss 뒤 kernel handle 재발견/adoption·새 Close·독립 물리 반환/fence 발행은 구현하지 않았다.
이 복구만으로 GPU claim·Unknown·Credit·quota·호출 slot을 해제하거나 정산하지 않는다.

## 원래 신원과 읽기 전용 journal

닫힌 profile `gpu-platform-runtime-allocation-raw-recovery/v1`은 directory/bootstrap_sha256/source만 받는다.
source는 기존 existing-only allocation source 입력이며 registration SHA/session/max_age가 원래 signed bootstrap source_policy와 정확히 같아야 한다.
caller raw·callback·추가 path/성공 boolean·session 변경은 받지 않는다. 모든 입력을 bounded strict JSON으로 IO 전에 검증·분리한다.
trusted installation의 bootstrap hash와 original directory pin은 운영자가 보존한 값이지 복구 시 새로 발견한 값이 아니다.

기존 `writer.lock`을 O_RDONLY/O_NOFOLLOW로 **생성·truncate 없이** 열어 exclusive nonblocking flock을 유지한다.
기존 owner나 다른 recovery가 보유 중이면 거절한다. fork-inherited 객체는 RLock 진입 전에 PID 검사를 한다.
SQLite는 mode=ro/query_only/trusted_schema=OFF다. 원래 두 table/네 immutable trigger/header/scope/public key와
bounded canonical signed sequence/hash chain을 기존 runtime_dispatch.replay로 검증한다. native journal에 append/repair/rollback하지 않는다.
`-journal/-wal/-shm`이 있으면 미완료 상태를 임의 복구하지 않는다. partial/corrupt/schema/alias/signature/다른 scope는 거절한다.
bootstrap/lock/database의 original inode·private owner/mode/link/stat identity와 directory pin을 전후·호출 중 재검사한다.
source의 실제 registration/key/token 파일도 재검사한다. 변경이나 quarantine은 성공 fallback 없이 거절한다.

## 하나의 기존 transport 경로

`runtime_allocation_raw`는 원래 snapshot/target/session/resources와 committed Close를 확인하는 순수 공통 검증이다.
native Open/Close가 commit됐으나 AllocationSnapshot 복사가 아직 없으면 메모리에서 정확한 원문 prefix만 투영한다.
이 투영은 native journal의 새 record나 새 시각이 아니다. outbox prefix가 정확히 같을 때만 missing raw를 기존 append 엔진에 복사한다.

복구된 outbox가 native AllocationSnapshot보다 앞서 있을 수 있다. 기존 publisher도 같은 투영을 비교하여 거절하지 않고,
정상 복원 후 빠진 native transport-copy record만 추가한다. 원래 Open/Close·grant·claim·시작/종료 시각은 바뀌지 않는다.
응답 유실 후 duplicate raw의 exact retry, lookup-before-retry/ACK/quarantine은 기존 AllocationOutbox를 사용한다.
flush는 원래 AuthorityRemote와 current registration 조회를 전후 사용한다. local 복구/open 중 HTTP나 자동 flush는 없다.
원문 복구/ACK는 현재 실행 허가·독립 fence·driver 반환의 증명이 아니다.
중앙 usage/release/원장/Credit/current auth/CAS/멱등/불변 이력/원자 감사·DB schema와 uv.lock은 변경하지 않았다.

## 운영 호출과 실패 처리

원래 installation이 남긴 private input을 사용한다. 새 directory/key/source/session을 만들거나 기존 원문을 덮어쓰지 않는다.

```sh
python -m gpu_platform_agent.runtime_allocation_recovery --input /absolute/private/recovery-input.json
python -m gpu_platform_agent.runtime_allocation_recovery --input /absolute/private/recovery-input.json --flush
```

첫 호출은 HTTP 없이 local committed raw 복구만 한다. 두 번째는 동일 복구 후 기존 중앙 relay로 전송한다.
output은 digest/count/false authority flags만이며 key/token/raw/DSN을 출력하지 않는다. 거절은 generic stderr/exit1이다.
반환·정산·실행 권위 flags는 모두 false다. 별도 agent entrypoint/lockfile schema/권한이나 새 host 설치는 추가하지 않았다.
hot journal, lost original source key, missing original native journal 또는 uncommitted Close는 원문을 보존하고 독립 복구 티켓으로 남긴다.
SQL/timeout·새 tenant/project·새 source로 과거 누락을 소급 수리하지 않는다.

## 검증 수준과 다음 필수 작업

신규33·고정1,339·관련19파일 source/새 offline prefix 각각 **651 수집/실행/통과**·fail/error/skip0이다.
원래4 Popen씩 terminal·699.566/690.991초·raw ID648/기존 import-time UUID3 정규화 후651 동일·원래 차이를 보존한다.
7제품31의존성 offline wheel·제품 module374는 새 prefix다. TEST 의존성/scripts bridge이며 공식 P2 여정은 미수용이다.
Ruff/format1,175/mypy569·전체470파일 **12,387은 수집만**·최종 전체 회귀 실행0(관련651 별도)이다.
예비 JSON text/bytes·bootstrap inode 검사와 ACK 기대 오류를 보정했다. 원래 예비9 중8통과/1실패·보정 tail7통과는 최종 수에 합산하지 않는다.
원래 private `/tmp/gp444.vJtaI0Dt`의 고정 source manifest/collection/plan·4 original Popen씩 terminal/JUnit·wheel/보존 검증을 대조한다.
SQL/uv.lock63·원본11/동결45/native62·이전 v443 private72·역사 signed raw는 보존했다. 보존35DB 접촉0이다.
실제 로컬 signed SQLite/outbox/lock·fresh process CLI·storage owner의 abrupt exit를 시험한다.
GPU/root/BPF/종료 양성 사실과 HTTP 포트는 TEST다. 해당 raw를 actual allocation/fence/물리 반환 권위로 수용하지 않는다.

다음은 **P1-O3 독립 launch-fence/deadline/physical-release 원문 생산자와 원래 중앙 적격 심사**다.
원래 Close 자체가 없고 original handles가 유실된 경우는 별도 독립 사실이 필요하다. 이번 재전송을 그 해결로 표시하지 않는다.
이어 공식 최신 제품/node rollout/current 적격→same LWS/GPU/모든 allocation 반환/기존 비영 정산·멀티노드
→same P2 offline 분리 DB/API·CLI·worker→P3 복구/운영/RC·최종 전체 회귀다.
동일 승인 host 조합은 반복 승인 없이 적용하되 NET_ADMIN/NET_RAW 확대나 새 민감 목적지는 추정하지 않는다. 첫 배포판은 미완료다.
