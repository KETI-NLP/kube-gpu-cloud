# v0.697 — 원래 exporter capture·서명 원문·pin 복구 통합

기준 `25ae5a7` / schema062. [검증 기록](../evidence/exporter-original-capture-v0697-2026-10-17.json). 실제 마지막 제품 수용은 source75d4796/image690/v694다. 새 V6는 LOCAL 구현·시험이며 실제 hook/GPU·물리 반환·중앙 정산·첫 배포판 수용이 아니다.

## 구현 경계

v696의 exporter-private 세대를 기존 grant 전 capture/actor/S1/원래 pin 복구에 연결했다. 기존 V5의 import→SGT→DMA graph는 바꾸거나 복제하지 않고 그대로 사용한다. V6만 다섯 번째 원래 trace port와 `RM_exports`, `export_private_coverage`를 갖는다. 같은 loaded NVIDIA ops/공개 priv의 성공 생성→원래 세대 kfree 복귀만 관측한다. callback 복귀·FD/Pod/프로세스 부재는 해제가 아니다. private 구조체·GPU 주소를 직렬화하지 않는다.

새 보고와 전체 target의 반환은 별개다. exporter-private free, 추적된 자원 개수의 균형이나 새 profile/서명/ACK는 backing/client/device/firmware·whole-target completeness, allocation/fence/물리 반환 또는 회계 권한이 아니다. 모든 관련 false 필드는 계속 false다. 기존 physical fact issuer·ALL/RM USER 거절·중앙 usage/release/원장/Credit·SQL/API를 바꾸지 않았다.

## 원래 수명·현재 권한·고장

공식 준비 경로의 opt-in은 기존 서명 설치 선언에서만 선택한다. 사용자 RPC는 provider/profile/ops 주소나 FD를 고를 수 없다. 원래 actor/owner/current·module·대상 cgroup과 정확한 coverage를 보존하며 새 observer를 재무장하지 않는다. 다섯 번째 exporter는 같은 source current를 native 불변 scope에 고정한다. pin 선언도 이 callback이 기존 graph의 원래 current와 같은지 확인한다.

V6 preflight는 예약 전에 같은 build의 공개 BTF/ops를 읽기 전용 확인한다. 원래 capture 시작은 다시 검사하며 preflight가 hook 부착·Ready·ALL·grant를 보장하지 않는다. 원래 raw native `state()`는 초기 counter 검사용으로 남겨 두고 V6 actor 포트에서만 `sample()` 보고를 호출한다. 초기 구현에서 이 이름이 충돌한 결함은 배포 전 기존 native 시험으로 찾아 수정했다.

S1은 기존 Start→pin intent→Known→Ready→Observation과 현재 권한·불변 hash/sequence·CAS를 사용한다. V6의 closed shape와 monotonic exporter 세대, 별도 hook ID/tag 및 원래 전체 capture hash를 검증한다. V5로 relabel하거나 exporter 필드를 누락/추가·퇴행·권위 승격할 수 없다. 부분 시작·Ready 응답 유실·부분/마지막 pin 결과 유실은 원래 prefix/불확실성을 보존하며 grant/refund나 재시작을 만들지 않는다. 추적 exporter가 pending이면 원래 observation close를 보류한다. 추적 metadata 완결 뒤에도 물리 반환은 별도 심사를 유지한다.

## 원래 128개 pin과 복구

새 명시적 pin profile은 V5의 원래115개에 exporter의5map/4program/4link13개만 추가한128개다. 전체 map 역할44개, 예정 hook42개·trace FD170개이며 추가분은4hook/5map/17FD/13pin이다. V1~V5의 profile·역할·wire·bytecode source는 보존한다. 선언 순서·종류·map 크기·의존·프로그램/링크 ID/tag·core dma_buf_export/kfree 이름·원래 inode·현재 권한/zero-miss를 검사한다. 익명 대체 FD/외부 source callback/추가 map·callback return을 채택하지 않는다.

owner 상실 뒤에는 기존 signed bootstrap/S1와 같은128개 영수증을 keyless RO로만 연다. 여섯 범위 전체 private history를 두 번 대조한 뒤 기존 다섯 범위 보고와 exporter 보고로 나눈다. 보고 개수뿐 아니라 각 범위가 내부적으로 유효한 같은-count 신원 교체도 거절한다. 새로운 observer·map/source/key/epoch·재구성이나 과거 Gap 보정은 없다. 원래 DB bytes와 pin 이름/inode 보존, 현재 permission·object loss 거절을 시험했다. 복구 출력의 continuity/whole-target/authority는 false다.

## 설치·검증 수준

공식 fresh-install import closure는 기존37개에 agent/evidence exporter 두 모듈만 더한39개다. 새 설치·재시작에서 missing/dependency/shadow/change/duplicate/symlink를 거절한다. 기존 wheel/Python/native 의존·uv.lock을 바꾸지 않았다. 새 offline ARM 설치물이나 실제 pilot image를 공급/재배포하지는 않았다.

최종 관련3865개 고유 항목을 수집·실행·최종 통과했다. 신규·확장 사례75개, 최종 실패/오류/skip0이며 최신 collection/JUnit node ID가 정확히 일치한다. 초기10개 CPU shard 가운데 actor의 기존 미지원 값 V6 시험1개가 새 지원 범위와 충돌했다. 생산 코드 변경 없이 그 TEST 문자열만 미지원 V7로 고치고 actor 파일과 유일한 직접 fixture 소비 파일 전체33개를 다시 실행했다. 초기 XML의 두 파일 결과는 모두 제외하고 보정33개로 대체했으며 그 실패를 green으로 표시하지 않는다. 두 파일33개는 중복 가산하지 않아 최종3865개이며, 초기·반복까지 실제 시험 호출3898회/통과3897회는 별도 기록이다.

보정의 전후 전체 source1704 SHA는 일치하고 나머지1703개(모든 생산 코드 포함)는 초기 실행부터 SHA 불변이다. 바뀐 TEST 파일도 한 문자열 외 모든 bytes와 fixture가 같음을 대조했다. 초기10shard 전체의 source 전후 SHA 일치를 주장하지 않는다. 기준1702개 중1683개는 불변이다. 전체 프로젝트 회귀 수집/실행0이며 RC 고정 후 전수는 남는다. 공식 선언/prepare-before-grant/원래 pin 목적지, S1 경쟁·현재 권한·응답 유실, 자기 FD만 정리, pin 부분 유실·선언 변조, owner 상실·keyless RO 및 새 설치 import를 검증했다. 모든 kernel/GPU/중앙 authority 양성 port는 TEST다.

예비 실행은 최종에 합산하지 않았다. 초기 native raw-state/report 충돌1과 기본 sandbox의 host-context fixture setup 오류13을 별도로 보존했다. native 메서드를 분리하고 기존 host-context TEST 절차에서 재검증했으며 생산 검사를 완화하지 않았다. 빈 page scope를 바꾸지 못한 TEST race는 원래 세대를 심고 내부 일관성을 보존한 신원 교체로 강화했다. pin 순서 fault 주입의 역대입이 no-op이던 TEST도 실제 swap으로 수정했고 선언 검사를 완화하지 않았다. 원래 XML과 최종 고정-source 결과를 구분한다.

보존 SQL001..062/uv.lock/원본11·동결45·native·역사적 서명 원문/민감 dump·oldGap/Unknown/예약/Credit·보존35DB는 변경하지 않았다. 실제 remote 코드·진단 전달의 이전 자동 심사 거절은 재시도/우회하지 않았으며 사용자 답변이 없는 요청을 승인으로 해석하지 않았다. 실제 부착/전역 kfree 영향·peer 마지막 참조·BPF verifier·source/S1/중앙 정산 수용은 아직 남는다. 이미 끝낸 OS·설치만 반복하거나 합성 결과로 그 간극을 메우지 않는다.

다음 **P1-O3/R2:** 기존 데이터 전달 범위의 미응답 확인 후 같은 build의 exporter/peer 마지막 참조·전역 core hook 영향을 공식 V6/39-module 설치물의 원래 capture와 함께 실제 검증한다. preexisting/pool/deferred/firmware·전체 inventory/독립 end/fence/host FD-VMA→같은 실제 사용자 GPU/S1/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit→지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 부분 metadata 권위 승격·완료한 OS/설치 반복·oldGap/Unknown 소급 해제0이다.
