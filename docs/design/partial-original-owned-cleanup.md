# 부분 생성 실패의 원래 Owned 정리와 공식 CLI

최신 후속: [원래 open 목록의 독립 cutoff](owned-original-inventory-cutoff.md)·[고유235 검증](../evidence/owned-original-inventory-cutoff-2026-10-29.json)이 아래 당시의 독립 CLI closed-only 제약을 보완했다. 원래 signed 목록·현재 명시 Root·전체 head/inventory CAS와 정확한 cutoff successor만 사용하며 native 현재 권한/잠금·Unknown은 유지한다. 아래633과 closed-only 설명은 당시 소스의 이력이다. 물리 반환·전체 host/FD/Raw 생산자 소실 수용은 여전히 아니다.

후속: [독립 정리의 원래 S1 보존](independent-stop-existing-s1.md)·[441건 검증](../evidence/independent-stop-existing-s1-2026-10-29.json)이 기존 참조 전 creator/empty-parent CLI의 재개방 결함과 로컬 CPU 부모 소실/EOF·writer 대기·독립 재개를 검증했다. 아래633은 당시 소스 이력이며 실제 GPU/전체 host·native FD/Raw 생산자 소실 수용은 여전히 아니다.

기준 `e2e66410` / v0.829 후속 / schema064. [검증](../evidence/partial-original-owned-cleanup-2026-10-29.json). [직전 연결](native-parent-owned-recovery.md)을 확장하며 새 allocation/fence·source·회계기는 만들지 않는다.

## 원인과 범위

직전 경로는 원래 native FD pair·CPU/GPU 참조가 모두 있는 같은 부모만 정리할 수 있었다. 하지만 원래 signed CPU reference를 남긴 뒤 GPU reference 전 실패하거나, GPU reference를 남겼어도 native pair를 ACK하기 전에 실패할 수 있다. 생성이 완성되지 않았다는 이유로 이미 존재하는 앱의 기존 Owned 정리를 막는 조건을 분리했다. 과거 실제 health 내부 예외를 이번에 재현·확정한 것은 아니다. Ollama 중지는 기존 완료 이력이며 실제 서비스·Rancher·GPU를 이번에 조회/변경하지 않았다.

## 원래 보존과 공식 경로

공식 frame의 이미 준비된 `FirstBootstrapJournal.reader`를 FirstKubelet→manager→NativeCustodian에 **객체 자체로** 빌려 준다. 새 파일명에서 original을 소급 채택하지 않는다. reader는 최초 metadata ACK 전 전달하고 최초 자식 생성 전에는 host history가 비어 있어야 한다. original RO 객체·현재 PID·startup/header/inode를 반복 검증하며 정상 original append의 head 변화 자체는 거절 사유로 삼지 않는다. 빌린 reader를 manager/custodian이 닫지 않는다.

원래 pair가 없을 때 부모 정리는 이 pre-effect reader와 원래 producer의 보유 pidfd positive exit, Known creator 응답을 요구한다. timeout·부분 스레드 종료·404·자식 반환값으로 대체하지 않는다. pair의 일부만 있거나 pin/snapshot/서명이 불일치하면 거절한다. pair가 완전하면 기존 더 강한 native/head/end 검증을 그대로 사용한다. **Raw 복구는 여전히 원래 pair·committed Close/fact를 필요로 하며** reader만 있다고 원문·source·fact를 생성하지 않는다.

기존 공식 명령은 그대로다.

```text
python -m gpu_platform_agent.runtime_gpu_host_runtime --cleanup-owned PRIVATE_RECOVERY
```

private 입력의 명시 승인된 현재 Root actor·같은 boot/namespace/설치 접근·expected S1 snapshot·원래 서명 참조·중앙 permission origin/token/CA를 사용한다. 새 actor를 request에서 자동 발견/승인하거나 creator로 등록하지 않는다. 원래 부모/control 객체가 없어도 기존 독립 승인 Owned 복구 actor로 아래 앱 정리를 호출할 수 있다. 이는 namespace 진입이나 arbitrary host 실행 기능을 새로 제공하는 것이 아니다. inspect/check/CRI/serve는 기존 완전한 공동 참조 계약을 유지한다.

| 원래 S1에 실제로 기록된 참조 | cleanup 경로 | 유지되는 한계 |
| --- | --- | --- |
| CPU + closed/nonempty GPU inventory | 기존 공동 GPU 먼저→CPU 정리 | 현재 모든 권한·공동 lease, Unknown 보존 |
| CPU만, GPU inventory key 없음 | 동일 CPU 정리 loop 재사용 | `OriginalCPUOnly`; GPU가 물리적으로 없다는 뜻 아님 |
| closed/nonempty GPU만, CPU reference key 없음 | 기존 GPU app 정리 | `OriginalGPUOnly`; CPU 종료/전체 host 정리 증거 아님 |
| 둘 다 없음, open/invalid GPU, 존재하지만 손상된 CPU/GPU | 거절 | 빈 inventory·대체 reference·새 bootstrap을 만들지 않음 |

scope는 원래 S1에서 유도하며 `cleanup_scope` 같은 새 선택 입력은 거절한다. CPU만 있는 경우 `NoOriginalGPUInventory`는 metadata 응답일 뿐 GPU absence/fence가 아니고 빈 GPU inventory event를 쓰지 않는다. GPU inventory가 있으면 기존 signed-member 검증과 cutoff CAS를 유지한다. 독립 CLI의 GPU 경로는 이미 closed인 원래 inventory를 요구하며 open inventory를 임의로 봉합하지 않는다.

CPU 정리는 기존 joint loop를 공통 함수로 추출했다. 별도 회계기나 native effect 구현은 없다. 기존 원래 handler의 deadline-stop/kill/delete·journal intent/result/멱등성·Unknown 처리를 사용한다. GPU/CPU 양쪽이 있으면 모든 GPU 앱 prerequisite를 확인하기 전 CPU 효과는 불가능하다. 효과 전후 현재 중앙/native Owned 마스크와 기존 lease를 재검사하며 마지막 느린 S1 읽기 후에도 권한을 다시 확인한다. 해당 마지막 권한 공백은 로컬 재현 실패로 확인한 뒤 보정했다.

누락 pair 경로에서는 native end를 측정/추정하거나 FD를 dispose하지 않는다. 존재하는 pair·할당/불확실 사본도 기존 조건 그대로 보존한다. 성공은 표시된 scope의 **기록된 앱 정리**일 뿐 `parent_stopped/root_detached/physical_release_verified/settlement_authorized`는 false다. Unknown create는 kill/delete 뒤에도 Unknown이며 중앙 Credit/usage/release/원장/slot은 이 경로에서 변경하지 않는다.

## 실제 시험과 공급

같은4425파일 SHA의 **관련20전체파일633수집/633실행/633통과(신규45)**다. 중복 없는102+77+454의 collection/JUnit 목록과 소스를 대조했다. 실패/오류/skip0·경고13(각 묶음 기존 deprecation2개 및 의도한 fork 음성7개)·JUnit 합2070.915초이며 병렬 wall time이 아니다. 각 새/tmp PG teardown 뒤 pidfile0이다. 전체 프로젝트 수집/회귀·실제 GPU 시험0이다. lint/format12·type6소스·diff/design과 SQL64/lock·원본11/동결45 보존 검사를 통과했다.

실제 개발호스트 CPU 자식/pipe/pidfd/fork, SQLite/서명/파일 교체/잠금과 새/tmp PostgreSQL/API를 사용한다. Root/SELF/OS/native/GPU 종료·권한 양성 일부는 명시 TEST port다. CPU-only 중앙 철회는 실제 로컬 DB/API를 사용하지만 driver/systemd 효과는 TEST다. 실제 GPU allocation·물리 반환/fence·비영 정산·전체 host 장애 수용으로 올리지 않는다.

원래 reader의 동일 bytes 교체/closed/다른 scope·기동 전 host history·빌린 reader 수명/metadata ACK 전 전달·원래 자식 종료·fork mutex·32경쟁·마지막 S1 중 권한 철회·부분 CPU/GPU 정리/replay·실제 중앙 철회·Unknown 불변·손상 참조 fallback 거절·기존 Raw strictness와 공동 복구 회귀를 포함한다. 기존 TEST 본문 변경은 원래 snapshot port 연결3곳뿐이며 제품 AST는 허용6파일의 지정 함수 밖에서 보존했다.

예비67사례의 최종 검사1실패와 별도 철회 재현1실패를 보정했다. TEST teardown/legacy K8s 준비의 실패·오류, CPU fixture의 반환 shape/하위 cgroup 오류를 제품 gate 완화 없이 수정했다. 집중21 중19통과/2실패는 새 GPU 최종 권한 검사 호출에 `state` 인자가 없던 제품 연결 오류였고, 보정 뒤 정확한 GPU4+공동1 사례5통과를 확인했다. 초기 정적 오류·예비24와 이5는 최종633에 가산하지 않는다. 감사106참조에 예비/JUnit·보정 이력을 보존한다.

`/tmp` 여유 확보 중 과거 완료 fixture 전체 이동은 socket에서 **이동 전 중단**했다. 대신 그 종료된 TEST 빌드 ELF2개/각15,308,675bytes만 `.local/gp-retained-test-builds.g5k6v2a0/`로 이동해 bytes/SHA/mode/owner를 대조했다. 원래 socket·서명/SQLite·현재 실행 fixture는 변경하지 않았다. 경로 mapping은 비공개 감사에 보존하며 inode/실행 권위 보존으로 주장하지 않는다. 자료 삭제는 없다.

개발 payload는 **910 / 077cff585c26123995cce1515dfc812e3ccc603edd96afe9e268985d16b01af9**다. agent4모듈과 별도 FirstKubelet/frame2개 변경·미공급이다. 실제 ARM b0b5/중앙317은 이전 수용 이력이며 이번 cluster/host/GPU/서비스/DB/source/Unknown/Credit 실제 재조회·변경·보존35DB 접근0이다. 다음 필요한 후보 공급 때 기존 미공급 보정과 package/script cohort를 함께 고정한다. 매 helper 변경의 포장/설치를 반복하지 않는다.

## 미완료 조건과 다음 개발·시험

앱 참조조차 없는 metadata-only 부분 생성은 이미 존재하는 `runtime_gpu_host_stop`/`runtime_node_parent_stop`의 Known unit/JobRemoved/empty-parent 계약과 대조해 연결·검증해야 하며, 새 정리기를 만드는 티켓이 아니다. open inventory에서 부모 전체 소실, 원래 frame/host 전체 장애·막힌 native IO의 독립 내구 제어도 이번에 미수용이다. 공식 CLI 부분 정리를 이 전체 fault-domain 복구나 과거 missing signed 원문의 복구로 표시하지 않는다. 새로운 owner/source·없는 Close/fact를 만들거나 Unknown을 강제 해제하지 않는다.

다음 필수는 전체 frame 소실/EOF에서 기존 독립 Owned·recorded creator/empty-parent stop 경로와 원래 Raw 보존을 검증하고, 막힌 IO의 독립 guardian/내구 제어 공백을 보완하는 것이다. 적격 실제 allocation/end/fence 생산·원복→같은 실행 P1 source/S1/Raw/archive/headACK·유실/재전송/재시작/current·중앙 비영GPU/LWS/지원 다중노드 정산→동일 설치의 공식 P2 사용자/복구 여정→P3 운영·장애·RPO/RTO/고정RC·최종 전체 회귀가 남는다. 완료 서비스 중지/같은 설치/관리 이동·선택 기능을 반복하지 않으며 첫 배포판 미완료다.
