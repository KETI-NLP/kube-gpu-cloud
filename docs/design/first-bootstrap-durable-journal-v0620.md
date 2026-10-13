# v0.620 — 중앙 발행 전 원래 S1 내구 기록 준비

## 범위와 발견한 결함

기준 `41ebe00` / DB schema062. 기존 TITAN RTX·GB10 두 노드를 재사용하는 P1-O3/R2 증분이다. 새 GPU·H200·별도 클러스터는 필수가 아니다. [v619 조사](first-admission-recovery-hardening-v0619.md)에서 과거 journal 부재는 삭제가 아니라 native 활성화 전 미생성 경로였음을 구분했다. 별도로 현재 startup은 attempt별 journal 디렉터리를 만들지 않는데 후속 `_configured`/S1 실행기는 그 디렉터리가 이미 준비돼 있어야 하는 구현 누락을 확인했다. 당시 health 내부 예외의 확정 원인이라고 주장하지 않는다.

이번은 이 준비 누락과 중앙 발행 전 내구 checkpoint를 구현한다. 새로운 회계기·authority·SQL·관측 source·서명 키·lease는 만들지 않는다. 제품 패키지·native 바이너리를 변경하지 않고 설치자에서 기존 `S1InstallJournal`을 재사용한다.

## 계약과 구현

`scripts/runtime_first_bootstrap_journal.py`의 `FirstBootstrapJournal`은 원래 프레임의 current callback과 독립적으로 제공된 private parent inode pin을 요구한다. startup은 기존 닫힌 Bootstrap profile이고 execution은 아직 None이어야 한다. 부모 아래 attempt UUID 이름의 새 0700 디렉터리만 exclusive 생성·fsync하며, 기존 디렉터리·파일·symlink·부분 생성 이력은 재사용/수리/삭제하지 않는다. 원래 PID/thread/callback·입력의 불변성 및 parent/child pin을 재검사한다.

그 디렉터리에서 기존 S1의 불변 header·hash-chain·SQLite synchronous EXTRA를 준비하고 writable connection을 닫는다. 같은 header의 read-only reader만 원래 프레임에 유지한다. 초기 operations/head를 검사하며, 이후 같은 header의 정당한 설치 이력 증가는 읽을 수 있지만 초기 empty checkpoint로 다시 제출할 수 없다. 손실·경합·재시작은 기존/부분 기록을 보존하고 FIRST 재생성을 거절한다. path 검사는 현재성을 확인하는 것이며 악의적 root의 모든 check-to-use 경쟁을 원자 lease로 해결했다고 주장하지 않는다.

공식 packet은 기존 first-driver와 동일한 source/SHA 검증 방식으로 저장소 helper를 내장한다. 호출자 제공 code/hash 및 전송 변조는 write 전에 거절한다. remote capsule에 `scripts` 패키지가 있다고 가정하거나 새로운 host 패키지를 공급하지 않는다. native frame은 원래 custody/kubelet/primary/manager/current subject 검사를 통과한 뒤 S1 준비를 하고, 준비 응답·poll·activation 직전에는 유지된 reader와 원래 callback을 검사한다. activation 이후는 같은 header의 이력 증가를 허용한다. close는 자신의 reader만 닫고 디렉터리/원문을 보존한다.

새 응답 `NativeExecutionBootstrapRetained`는 `bootstrap_journal_prepared=true`와 `no_runtime_attempt=true`를 사용한다. 이미 S1을 만들었으므로 구형 `no_S1_or_runtime_attempt=true`를 그대로 발행하지 않는다. receiver는 profile/필드 집합·attempt/path·private pin·header digest·head·false authority를 검사하고 응답을 불변 pin으로 고정한다. 구형 응답은 읽기 호환만 유지한다. 통합 `FirstPilotDriver`의 새 admission은 새 checkpoint 및 같은 original port의 fresh poll이 필수이며, 구형/변경된 응답으로 시작할 수 없다.

## 권위와 복구 경계

이 header는 원래 선언에 묶인 내구 메타데이터이지 signed allocation/fence/physical release 증거가 아니다. 초기 빈 S1도 NeverAllocated가 아니다. callback 성공이나 새 응답을 기존 중앙 회계·현재 권한·CAS·멱등성·불변 이력·Unknown 처리의 대체로 쓰지 않는다. v619의 각 중앙 effect 직전 current guard는 그대로 유지한다.

과거 known-UID/ApiAbsent 실행의 Unknown180·예약·exposure block·원문은 보존한다. 이번 새 준비 기록으로 과거 누락을 소급하거나 반환/환불하지 않는다. 발행 후 원래 owner loss에 대한 guardian·적격 독립 physical/fence 복구는 아직 남은 R2 작업이다. 준비 checkpoint는 이 문제를 모두 해결한 것이 아니다.

## 검증과 다음 작업

실제 로컬 /tmp 파일·기존 SQLite S1 및 CPU Popen/파이프를 시험한다. bootstrap/kernel/Kubernetes 양성 선언은 명시적 TEST이며 실제 GPU/클러스터 수용과 구분한다. 상세 실행·수집 수와 실패한 예비 실행은 [검증 자료](../evidence/first-bootstrap-durable-journal-v0620-2026-10-13.json)에 기록한다. 이번 실제 클러스터 변경·새 installation/admission·GPU 실행은 없으며 제품의 마지막 실제 수용은 source b401f05/image616이다.

다음 필수 티켓은 **P1-O3/R2 발행 직후/관측 준비 중 원래 owner loss의 guardian 및 내구 복구 경로**다. 같은 두 노드에서 기존 제어 provenance/current ownership과 전향적 physical/native gate를 실제 검증하고, old pilot/Unknown을 보존한 독립 예산·자격의 수용 경계를 확정한 뒤 통합 실행한다. 이어 실제 NRI/raw/headACK/current·GPU·독립 반환·기존 중앙 비영 정산/다중 노드→그 동일 설치 P2 사용자/설치·복구→P3 운영/RC·고정 source 전수다. 마친 공급/RBAC를 반복하거나 선택 기능을 추가하지 않는다. 첫 배포판은 미완료다.
