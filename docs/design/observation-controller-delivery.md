# 기존 인증 제어에서 원래 관측의 중앙 전송

2026-10-25 · v0.829 후속 / schema064 · 기준 `7c4e8185`.
[검증 기록](../evidence/observation-controller-delivery-2026-10-25.json) · [직전 종료 원문 제어](exited-history-controller.md).

## 연결한 범위

직전 `rm-history-finish-exited`는 원래 mode41의 Raw·Planned End/Cleanup과 로컬
outbox 복사까지만 수행한다. 별도 내부 함수에만 있던 중앙 전송을 기존 private
`RuntimeControlServer`/`RuntimeControlClient`의 명시 `observation-flush`에 연결했다.
같은 `OriginalGSPObserverRelay.flush`와 기존 outbox의 head/receipt/ACK/archive 검사를
사용한다. 새 source·센서/mode·journal·키·회계기·SQL·physical selector는 없다.

이 명령은 관측을 새로 Read/arm하거나 종료하지 않는다. 이미 수집한 원문을 전송하며,
종료 수집이나 전체 prefix 완료의 대용물이 아니다. state/Delete/Owned 복구에 새로운
수집·전송 조건을 강제하지 않는다. 기존907 설치물·실제 daemon/listener·클러스터를
변경하지 않았으며, API 구현과 실제 사용자 실행 수용은 구분한다.

## 계약·권한·잠금

요청은 기존 세 필드 `operation="observation-flush"`, 원래 `target_sha256`, 원래
`custody_sha256`뿐이다. 경로·source/key/epoch·provider·PID/FD·timeout을 요청으로
선택하지 못한다. 기존 TLS1.3 상호 인증·정확한 server DER pin과 IO10초,
request1024/response65536 한도는 유지한다. 자동 재시도나 native 취소는 없다.

제어 서버는 creator metadata→원래 journal lease 순서 안에서 현재 peer/target/
custody/operation을 인가한다. Node는 원래 issuer·동일 threaded capture와 사전 bound
relay/origin/recorder의 구체 type·slot/pin·현재 user/source 권한을 확인한다.
그 뒤 잠금을 놓고 기존 relay를 호출한다. 로컬 내구 복사는 기존 짧은 metadata 구간을
사용하지만 **중앙 관측 전송 중에는 creator metadata/journal lease를 보유하지 않는다**.

전송 후 Node가 같은 issuer/capture/relay 객체와 현재 binding/권한을 다시 검사하고,
제어 서버도 같은 lease 안에서 issuer와 peer의 현재 인가를 재검사한 뒤에만 응답한다.
전송 사이 철회/교체가 있으면 성공 응답을 거절한다. 이미 COMMIT한 원문이나 ACK를
되돌리거나 없애지는 않는다. 원래 owner/capture를 잃으면 새 holder로 채택하지 않고
기존 keyless outbox 복구 경로를 사용한다.

응답은 원래 target/operation, `native_invoked=False`, 음수가 아닌 정수
`sessions`/`retained`/`delivered`, 기존 일곱 false 권위 flag만 허용한다.
counts는 복사 snapshot과 새 ACK 수의 metadata다. 최신 전체 head의 연속성·현재성,
archive 검증 완료·물리 반환·정산 권위를 뜻하지 않는다. 원문·자격·주소는 응답하지 않는다.

## 유실·재전송·archive 구분

중앙 COMMIT 후 응답 유실, 로컬 ACK 후 controller 응답 유실은 결과 불확실로 남는다.
기록을 확인하고 같은 원래 graph에서 명시 재요청하면 기존 receipt/head와 불변 envelope를
대조한다. ACK가 있는 행을 새 source로 재서명하거나 sensor를 다시 읽지 않는다.
동시 전송의 ACK는 기존 SQLite 원자 비교/멱등 경로를 그대로 사용한다.

수신 ACK/Hot과 `ArchiveVerified`는 별개다. flush의 `verify_archives=True`는 기존
프로토콜을 확인하고 검증된 archive가 있으면 원문·서명·receipt·witness를 대조하지만,
Hot 자료를 운영자 대신 ArchiveVerified로 바꾸지는 않는다. 시험도 별도 기존
intent→verify→export API로 검증·내보내기한 뒤 원래 batch와 비교하고 witness를 재조회한다.
이 어느 단계도 GPU 반환·실행 차단이나 Credit 정산의 권한이 아니다.

## 실제 실행한 시험과 실패 이력

제품2·TEST1파일을 변경했다. 최종 같은4316파일 SHA에서 관련 **6개 전체 파일
158수집/158실행/158통과(신규29)**·474phase·원래 프로세스2개 exit0이다.
전체 프로젝트 수집·전수 실행은0이며 이전 소스 결과를 합산하지 않는다.

신규29건은 로컬 실제 controller mTLS, 전송 중 다른 worker의 두 원래 잠금 획득,
controller 응답 유실 뒤 ACK 보존/업로드 없는 재조회, 동시 ACK 멱등성, 전송 중
controller 철회, 미허용 peer의 파일/중앙 IO 전 거절, 전후 원래 객체/현재 권한 손실,
닫힌 counts 응답과 일곱 권위 승격 거절을 포함한다.

종료 mode41 원문의 큰 fragment는 `GPUNode.dispatch`와 TEST 전송 adapter를 통해
실제 로컬 API·archive·새 PostgreSQL로 보냈다. 중간 중앙 COMMIT 응답 유실 뒤 같은
불변 원문·keyless outbox 재열기, 기존 운영자 archive intent/verify/export·witness 재조회와
비영 ledger/Credit hold/reservation/quota 불변을 검증했다. 이 시험과 controller TLS
시험을 실제 pilot의 단일 end-to-end 경로로 합성하지 않는다. GPU/OCI/cgroup/BPF 입력은 TEST다.

기존129건은 controller45·GPUNode20·공식 observer19·GSP recovery30·실제 disposable
CPU pidfd15다. CPU pidfd/로컬 TLS/S1/SQLite/API/PG 시험은 실제 로컬 실행이며 GPU 권위가 아니다.
최종 새 `/tmp` PG session2개가 종료됐고 해당 fixture 잔여 postmaster.pid는0이다.
Ruff check/format3파일·제품2 mypy·diff 검사가 통과했다.

초기20건은 call20통과지만 TEST 정리 오류5/exit1이었다. IO 금지 주입을 요청 범위로
좁혀 정상 owned local copy 정리를 복구했다. 다음29건은28통과/1 TEST 기대값 실패였고,
Hot/ACK만으로 bundle을 기대하던 시험을 기존 archive intent/verify/export 호출로 고쳤다.
그 당시 기존129통과와 이 예비 결과는 보존하되 최종158에 가산하지 않았다.
제품 코드는 예비 시험 이후 바꾸지 않았고 최종 두 묶음을 같은 소스로 다시 실행했다.

감사53참조·원래 수집/phase/JUnit/log/exit·전후 전체 SHA는 검증 JSON에 연결했다.
감사 SHA는 `b7a642ebcf8f11357a310f16fd7f017ed1cdb24af5fb5c3dd075ec3bfe79a90b`다.
SQL001..064·uv.lock·원본11·동결45 해시를 보존했고 보존35DB 접근은0이다.
실제 cluster/GPU/source/listener·DB·설치/전환 작업은0이며 제품 변경은 미배포다.

## 다음 필수 개발·시험

P1-O3/R2에서 **같은 실제 원래 daemon/controller/user/source/S1 lifetime**에 명시 종료
Raw→중앙 archive/headACK·유실/재전송·재시작/current를 연결해 수용해야 한다.
private class 구현이나 이번 TEST adapter를 실제 daemon/listener 배치로 표시하지 않는다.
적격 exact580 allocation/backing/공유·위임/지연/firmware·독립 end/fence composite도 남는다.
관측 종료·ACK·archive 검증으로 이를 대체하지 않는다.

이어 기존 중앙 실제 비영GPU/LWS 정산·지원 다중노드 학습/추론→동일P2 공식 offline/
TLS/분리역할·API/CLI/worker 사용자 여정과 복구→고정 P3/RC·최종 전체 회귀를 수행한다.
완료한 actual64·같은 공급/반입/CAS·ALL/reset을 상징적 진척으로 반복하거나 새
source/project로 과거 Gap/Unknown/Credit/slot을 우회하지 않는다. **첫 팀 배포판은 미완료**다.
