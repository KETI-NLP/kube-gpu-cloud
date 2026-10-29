# 독립 정리 CLI의 원래 S1 보존과 부모 소실 검증

현재 후속: [입력 소실과 원래 pidfd 중지](original-input-loss-stop.md)는 같은 stdin HUP를 읽기 없이 감시하고 단회 TERM을 metadata 잠금에서 분리했다. 관련12전체파일389수집/실행/통과(신규52)·개발911/75ad2b7c·미공급이다. 아래 기존 S1/정리 조건·불확실 worker/FD 보존은 그대로이며, 감시 thread는 전체 frame/host 소실·실제 native IO 취소·GPU 반환을 증명하지 않는다. 다음 필수는 그 독립 FD/실제 backend 경계와 같은P1→동일P2/P3/RC·최종 전수다.

기준 `9e1a8988` / v0.829 후속 / schema064. [검증](../evidence/independent-stop-existing-s1-2026-10-29.json). [부분 참조 Owned 정리](partial-original-owned-cleanup.md)의 후속으로, 참조 전 metadata 정리는 기존 `runtime_gpu_host_stop`/`runtime_node_parent_stop`을 재사용했다. 새 guardian·상태 권위·정리기·회계기는 없다.

후속 [native 기존 store 보존](native-journal-existing-store.md)은 별도인 공통 SignedDispatchJournal의 대체 lock/DB 생성·live 경로 교체5실패를 보정했다. 관련589는 최신 소스의 별도 로컬 수용이며 아래441/S1 보정을 다시 실행한 수나 실제 GPU 수용으로 합치지 않는다. 엄격 read-only raw의 hot sidecar 거절과 기존 native writer의 정상 SQLite crash rollback은 서로 다른 경로로 유지한다.

## 확인한 결함과 최소 보정

기존 `--stop-creator`, `--stop-node-parent`, `--stop-node-parent-host`의 공통 경로는 read-only S1→파일 pin→쓰기용 재개방→pin/header/snapshot 대조였다. 그러나 쓰기용 재개방이 기본 생성 모드여서 **최종 대조에서 거절하더라도** 연결 직전 사라진 파일을 새로 만들거나 빈 대체 파일을 초기화할 수 있었다. 새/tmp fixture의 creator/parent 두 명령 × missing/empty 교체 네 사례가 모두 실패해 이를 재현했다. 기존 실제 클러스터에서 이 결함이 발생했다고 주장하지 않는다.

제품 AST 변경은 `S1InstallJournal(..., existing_only=True)` 한 keyword뿐이다. 기존 SQLite `mode=rw`와 검증 전용 초기화 분기를 사용해 O_CREAT·DDL·scope 생성·repair/migrate 없이 원래 store만 연다. 기존 pin/header/전체 host snapshot 대조·현재 승인 Root actor·같은 boot/namespace·원래 PID1 stream·unit InvocationID/cgroup·JobRemoved·CAS/hash chain·empty-parent 조건은 그대로다. 기본 생성자는 새 설치에서 계속 사용하며 복구용 생성자를 새로 만들지 않았다.

## 실제 로컬 프로세스 장애와 기존 경로 연결

새 TEST fixture는 실제 개발호스트의 CPU controller가 기존 S1에 parent/creator/daemon Known metadata를 남긴 뒤, 별도 CPU worker가 같은 S1을 `existing_only`로 열고 SQLite `BEGIN IMMEDIATE` writer를 유지하게 한다. Root/PID1/placement/daemon 실행·unit readback/JobRemoved 양성은 명시 TEST다. 실제 `OriginalManagerLifetime`은 원래 controller kernel pidfd를 감시한다.

controller SIGKILL은 positive 원래 process exit로 stop Event를 설정한다. 실제 입력 EOF는 기존 frame의 `_retain_after_input_loss`→원래 manager의 단회 pidfd TERM→기존 retention을 사용한다. EOF를 controller 종료로 표시하지 않는다. 두 경우 모두 **기존 Event/TERM은 진행 중 작업을 취소하거나 writer를 버리지 않는다.** 별도 pipe의 명시적 TEST release 전에는 같은 worker가 유지되고 새 CLI는 기존 SQLite CAS/잠금에서 거절돼 control effect0·S1 bytes 불변이다. 이 pipe 대기는 CPU I/O stand-in이며 실제 CUDA/native 호출이 아니다.

worker가 원래 transaction을 rollback하고 positive 종료한 뒤, 새로운 CLI 프로세스가 원래 private startup/S1을 읽어 기존 creator stop을 수행한다. 테스트는 제품 `main`·실제 input decoder·S1/hash/CAS·기존 stop classes를 사용하고 Root/PID1/cgroup/syscall 양성만 TEST port로 분리했다. 새 admission·Kubernetes transport·source·owner 채택은 없다. 원래 daemon Exited 결과를 새로 만들지 않고 원래 행을 그대로 둔다. 이후 parent 정리는 기존 recorded creator JobRemoved(done)과 현재 empty 검사를 모두 요구한다.

| 장애/경쟁 | 검증 결과 | 권위로 해석하지 않는 것 |
| --- | --- | --- |
| 원래 controller SIGKILL 또는 EOF + worker writer 대기 | worker 보존·새 CLI 거절·effect0/S1 bytes 동일 | Event/TERM/timeout을 IO 취소·GPU 종료로 해석하지 않음 |
| Result 내구화 뒤 stdout 유실 | 새 프로세스가 기존 결과만 반환·두 번째 Stop0 | unit 404가 완료 근거 아님 |
| 원래 JobRemoved 유실 | 새 관측자가 인수/재발행 못 함·Unknown 보존·parent 거절 | missing unit/새 listener를 결과로 쓰지 않음 |
| 두 독립 CLI 프로세스 경쟁 | 기존 CAS로 creator1회·empty-parent1회만 발행 | 새로운 global store/lock/회계기 없음 |
| 원래 daemon StopIntent Unknown 또는 현재 populated1 | 원래 Unknown 유지·parent effect0 | creator job done을 daemon exit·empty·물리 반환으로 올리지 않음 |

결과의 allocation/physical-release/settlement는 항상 false다. 이 metadata-only 경로는 GPU/member 참조가 없는 기존 empty-parent 계약이며 GPU graph drain을 대신하지 않는다. 과거 실제 health 내부 예외·Unknown/Credit의 원인 해결 또는 해제로 표시하지 않는다.

## 실제 시험과 공급

같은4429파일 SHA의 **관련9전체파일441수집/441실행/441통과(신규16)**다. 중복 없는259+182의 source/collection/JUnit을 대조했다. 실패/오류/skip0·경고4(각 묶음 기존 deprecation2)·JUnit 합644.076초이며 병렬 wall time이 아니다. 각 새/tmp PG 종료 뒤 pidfile0이다. 전체 프로젝트 수집/회귀·실제 GPU 시험0이다. 기존 allocation/release Raw 복구의 committed 원문·writer 잠금·철회/응답 유실/재전송 회귀도 포함하지만 새 native fact를 생산하지 않는다.

baseline4실패와 예비10/6통과는 최종441에 가산하지 않는다. TEST formatting/import/closure binding과 적용되지 않은 patch context 오류는 소스 고정 전에 바로잡았다. 제품 guard 완화0이다. lint/format3·type1소스·diff/design, SQL64/lock·원본11/동결45와 모든 기존 TEST 본문을 보존했다. 감사57참조에는 두 source 목록·정확한 수집/JUnit·예비 실패·static 결과가 포함된다.

개발 payload는 **910 / 6b17861a76f1b0438006ceeeb11de5aa8ffde40ec0c61174d01f0ea300ef2257**다. 이번 agent1모듈 변경·새 운영 script/native/wheel/캡슐·host/중앙 공급0이다. 기존 미공급 보정과 다음 필요한 후보 cohort에 함께 포함한다. 실제 ARM b0b5/중앙317은 이전 수용 이력·이번 실제 cluster/host/GPU/서비스/DB/source/Unknown/Credit 조회·변경/보존35DB 접근0이다. 새로운 host 권한이나 설정을 요청/적용하지 않았다.

## 다음 필수 개발·시험

이번은 실제 로컬 CPU fault mechanics와 TEST PID1 metadata 복구 수용이다. privileged 전체 frame·실제 native in-flight·전체 host 재부팅 또는 GPU 앱의 독립 종료/fence·비영 정산 수용이 아니다. 원래 GPU graph의 open inventory·원래 native FD/Raw 생산자 전체 소실을 견디는 보존/독립 제어 경계와 적격 실제 allocation/end/fence가 남는다. 없는 pair/Close/fact를 새 actor/source로 보충하지 않는다.

다음은 이 GPU/FD/Raw 경계를 기존 journal·Owned·수명 감시로 연결하고 실패/경쟁/재시작을 검증하는 P1-O3/R2다. 이어 같은 실행 P1 source/S1/Raw/archive/headACK·유실/재전송/current·중앙 비영GPU/LWS/지원 다중노드 정산→동일 설치 P2 공식 사용자·복구 여정→P3 배포/운영/장애/RPO·RTO/고정RC·최종 전수가 필수다. 완료 metadata 정리/같은 설치/서비스 중지·Rancher 이동을 반복하거나 선택 기능으로 종료 조건을 늘리지 않으며 첫 배포판 미완료다.
