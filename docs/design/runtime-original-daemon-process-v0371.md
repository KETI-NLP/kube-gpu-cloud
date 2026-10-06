# v0.371 — 원래 daemon 기동을 제품 Python으로 연결

2026-10-06 KST, 기준 `fd1ad1a`, DB schema062.
[검증](../evidence/runtime-original-daemon-process-v0371-2026-10-06.json).

## 구현과 기존 권위의 재사용

P1-O3의 private 기동 driver에 있던 원래 creator FD 상속·capability 제거·자식 보유 절차를
`runtime_daemon_process.OriginalDaemonProcess`로 옮겼다. 설치기가 독립 승인한 전체 v5 pair/
config와 기존 `KernelProcessHandle`을 받는다. hash는 무결성이며 정책 승인이나 v5 build의
증명이 아니다. source/member/service/중앙 권한·native/OS·서명 first/Owned는 여전히 별도다.
새 source/key/journal/상태 권위/회계기·임의 명령·자동 재기동·process 발견/채택은 없다.

config의 private prefix/root/state/socket와 imports/TCP/debug/metrics 비활성을 확인하고 기존
sealed ELF와 완전 봉인 config를 실행한다. 부모의 환경/credential을 전달하지 않고 고정
PATH/LANG/TMPDIR 및 원래 creator FD만 사용한다. 새 독립 Python interpreter의 고정 bootstrap이
NNP1·CapE/P/I0을 설정한 뒤 daemon으로 exec한다. `preexec_fn`을 쓰지 않아 기존 worker/gRPC
thread의 fork 이후 Python lock 상태에 의존하지 않는다. 부모 capability/namespace는 바꾸지 않는다.

같은 calling-thread namespace와 cgroup view를 생성 전 검사한다. 원래 unreaped child의 pidfd를
확보한 뒤에만 부모가 bootstrap pipe를 진행시킨다. FD 확보 실패는 EOF로 Go 실행 전에 거절한다.
원래 PID를 다시 찾아 채택하거나 다른 PID로 signal하지 않는다. IO 전 attempted·private0600
O_EXCL log를 고정하고 같은 객체/동시 호출/새 객체의 기존 log 재시도 모두 재기동하지 않는다.

start는 승인 ELF의 살아 있는 같은 자식·Cap0/NNP1만 확인해 기존 held handle을 반환한다.
gRPC readiness/동일 wire peer/native/Ready/allocation/fence 증명이 아니다. 이 SAME handle을
기존 `OriginalDaemonCreator`·member lease·`OriginalSandboxService`에 넘긴다. metadata worker
재시작에는 원래 객체/handle을 유지하고 전체 manager 유실은 기존 signed Owned로 복구한다.

명시 stop은 fresh input/current가 철회돼도 원래 held child에만 SIGTERM하고 terminal을 관찰한다.
timeout에는 원래 handle/log/불확실성을 보존하며 SIGKILL·대체 daemon·native stop/remove는 없다.
close는 terminal child의 own FD만 닫고 borrowed creator는 닫지 않는다. daemon 종료/timeout/
Pod·API 부재를 물리 반환이나 Unknown 예약·Credit·slot 해제로 해석하지 않는다.

## 봉인 ELF의 kernel 신원 호환 보정

기존 `ShimIdentity`는 링크 수1인 실행 파일만 읽어, `sealed_binary`의 링크 수0 memfd를 거절했다.
원래 `/proc/PID/exe` kernel FD를 읽는 경우에만 `sealed_executable=True`를 사용한다.
regular/owner/mode/크기/전후 inode·bytes/ELF SHA·같은 pidfd 검사를 유지하고 링크 수0이면
WRITE/GROW/SHRINK/SEAL 네 봉인을 모두 요구한다. 미봉인·부분 봉인·삭제된 ordinary file은
거절한다. 일반 path/config/input의 기본 링크 수1 조건은 그대로다. 봉인은 실행 파일 무결성이지
member/native/OS/GPU 권한이 아니다.

## 검증 수준과 다음 필수 작업

최종 source5 고정·비중복16파일 **573 수집/573 실행/573 통과**·신규41이다. process/kernel224·
source/RPC125·install/release224이며 실패/오류/skip0다. 전체393파일 **9,739 수집만**, 전체 RC
실행/통과0다. static Python4/mypy2 통과이며 scoped_runc의 기존 mypy2진단은 기준/현재에서 같은
메시지로 확인했다. 전체 mypy 통과가 아니다. fresh offline7wheel/31dependency/27console/591payload·
wheel-only11module·보호63/원본11/동결45/native62·manifests/history·own fixture 잔여0이다.

초기 sandbox28 중1통과/27setup오류는 private cgroup view 거절이다. 실제 개발 host의 초기28은
23통과/5실패였고 봉인 ELF 호환 보정 후37/37·handshake/실패 보강 후40/40이었다. 최초 병렬
16파일572 중570통과/2실패는 source Begin/creator lease 결합이었다. 모든 원래 terminal 뒤 calling
thread view 검사를 보강하고 새 fixture에서 최종573을 재실행했다. 초기 수를 합산하지 않으며,
shard 수/소스가 다른 최종 통과를 최초 병렬 실패의 인과 해결이나 actual 부하 수용으로 올리지 않는다.

현재 공식 v5 amd64 ELF SHA를 보존한 새 로컬 prefix에서 원래 Version2회·같은 UID foreign
UNAVAILABLE·same held handle/Cap0/NNP1·명시 own pidfd 종료0을 확인했다. 첫 local pair는 기본
Root socket chown이 개발 UID에서 실패해 원문을 보존했고 TEST UID/GID만 맞춘 새 경로로 재검증했다.
최종 소스에서도 새 경로로 다시 통과했다. native Go 전체 suite/새 두 arch pair build/ARM 실행은
이번에 재실행하지 않았으며 v370의 동일 native62/두 arch bytes는 이전 증거다.

개발 호스트의 실제 kernel/ELF/Unix gRPC를
쓰는 로컬 시험과 actual isolated pilot을 구분한다. 로컬 v5 Version은 CRI를 끈 disposable
config이며 전체 source/native CPU 수용이 아니다. 실제 image350/nodepayload9b8e9c8/v365 pair와
역사 원문·Unknown은 교체하지 않는다. 이전 v370 중앙 READ ONLY 확인을 새 실제 수용으로 올리지 않는다.

현재 코드의 `CreditExecution.prepare→uncertain`은 tenant Unknown/기한 경과 hold가 있으면
`CreditExposureUncertain`으로 새 예약을 거절한다. 같은 프로젝트의 새 LWS 부재만으로 이 거절을
추정하지 않는다. 이번은 코드 경로 확인이며 actual 새 예약 호출이나 fresh 중앙 조회는 하지 않았다.
다음 실제 작업에서 현재 Credit/권한·원래 실행의 적격 복구 증거를 재대조하며 이 보호를 우회하지 않는다.

다음 필수 **P1-O3**: 공식 설치기가 승인한 pair/config와 이 기동기를 original view·독립 source/
signed Owned·현재 중앙 권한·same 적격 LWS의 기존 service/lease/caller/CNI/native/OS에 연결한다.
actual full CPU/absolute deadline·단절/전체 manager 복원/철회/경쟁/부하 → GPU allocation/fence·
같은 LWS 비영 중앙 정산/멀티노드/진척·ETA/중지/drain → 동일 offline P2 공식 API/CLI/worker 여정
→ 실제 P3 복구/RPO/RTO·고정 전체 RC다. 취소 실행 재실행·소급 source·SQL/timeout/새 project 우회·
같은 승인 반복·선택 기능 추가 없음이다. 첫 팀 배포판/목표는 아직 미완료다.
