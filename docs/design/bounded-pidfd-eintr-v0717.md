# v0.717 — held pidfd의 실제 EINTR와 제한된 읽기 재검사

기준 main `5bbf899a6f0ed7ed06832e9ba3b4777f54af124f` / schema062, 구현 branch의 부모는 `d2c26fa`다. [실제 자가 커널 관측·보정·최종 시험·진단 원문](../evidence/bounded-pidfd-eintr-v0717-2026-10-17.json). source1713 중 기존1711개는 불변이며 변경은 Go client1개와 새 Go TEST1개뿐이다. 원전수10765가 main/source1712를 읽는 동안 변경하지 않았고 실제 종료까지 보존했다. 이번은 LOCAL 구현·시험이며 실제 제품은690/수용694·후보712 LOCAL/697 철회·첫 배포판 미완료다.

## 실제 관측과 보정 근거

새로 만든 개발 호스트의 자가 시험 process가 자기 pidfd와 자기 thread에만 SIGURG를 사용했다. 10초의 고정 한도에서 `Poll(0)` 13281531회 중 정상 alive13272600회·**EINTR8931회**를 관측했고, 다른 poll 오류/뜻밖의 readiness/신호 오류0·마지막 자기 pidfd alive를 확인했다. 원래 pytest/pilot/외부 PID에는 신호·ptrace/GDB/attach·재시작하지 않았다. 이는 인위적으로 인터럽트를 준 **로컬 실제 커널** 시험이며 일반 부하에서의 발생 빈도나 역사적 Finish 실패의 정확한 원인을 증명하지 않는다.

기존 `heldPeer.kernelCurrent`는 `Poll(0)`의 모든 오류를 즉시 거절했다. 새 private helper는 **동일한 held FD/interest·timeout0인 읽기 전용 syscall만 exact EINTR일 때 최대3회** 수행한다. syscall 관측 성공 뒤의 pidfd/fdinfo PID·boot/start/uid/gid/namespace/ELF·record/socket 신원 검사는 그대로다. helper와 그 호출 한 줄을 제거하면 기존 client 파일 전체가 byte 일치함을 대조했다. production 호출의 poll은 계속 `unix.Poll`로 고정되며 RPC caller/provider 선택지는 없다.

지속 EINTR, peer readiness/종료, EBADF/EAGAIN·알 수 없는 wrapped 오류는 기존 caller가 계속 거절한다. 무한 루프·시간 연장·RPC 재전송·재연결·새 observer/source·새 실행 시도는 없다. caller cancellation/current 재검사·CAS·멱등성·불변 이력·원래 usage/release/원장/Credit 및 원자 회계/감사는 변경하지 않았다. 커널의 일시적인 관측 실패를 재관측할 뿐 물리 반환/fence/정산 권한을 만들지 않는다.

## 실제 최종 시험과 보존한 초기 오류

동일 동작의 한 번 호출 helper를 먼저 두고 새 조건9개를 검증했다. 상위 TEST1개를 포함한 Go 집계는 **red10 run/종료·4통과/6실패→green10통과**다. 상위 실패를 별도 결함으로 세지 않는다. 살아 있는 FD·1/2회 인터럽트 뒤 alive·도중 peer 종료/다른 오류·3회 지속 인터럽트·unknown 오류 비재시도·같은 FD/interest/0 timeout을 검증했다. 단위 syscall port는 TEST이며 실제 allocation/fence 권한이 아니다.

안정화 source1713에서 native 전체10패키지 중 TEST가 있는8패키지는 **664 run/종료/통과**, 별도 race도 **664 run/종료/통과**다. 각130개 상위 TEST·하위 포함 집계이며 서로 합산하지 않는다. 나머지2개 fixture 패키지는 TEST가 없어 통과 수로 세지 않는다. TEST skip/실패0·raw Go event의 같은 package/TEST 집합·source 전후SHA를 대조했다.

최종 Python 관련5파일은 **125수집/125 call/125종료/125통과**, collection/raw JSONL/report/JUnit·source1713 전후SHA exact다. source publication/current·실패/응답 유실·32 CAS·경쟁/owner 재시작·원래 GPU plan/host member·ACK budget·Finish 불확실성을 포함한다. 첫125건은13 call/통과·112 setup 오류였으며 원문을 별도 보존·가산0이다. 같은 Go fixture build를 별도로 재현해 VCS metadata exit128을 확인했다. TEST 전용 `GOFLAGS=-buildvcs=false`와 명시적 source1713 SHA로 도구 환경만 교정했고 제품/TEST·native/RPC 제한 시간·기대값·권한 검사는 변경하지 않았다. 초기 결과를 성공으로 바꾸지 않았다.

정적13명령(ruff/format·mypy680·OpenAPI/proto·문서·diff·전체 수집·Go readonly build/vet/format)도 actual exit0이다. 현재 Python 전체681파일 **21502건은 수집만·수정 source의 전수 실행/통과0**이다. 이전 소스·원전수·진단/관련 시험의 통과를 새 전수에 가산하지 않는다.

## 끝난 순서 진단과 미확정인 역사적 원인

원래31파일/885항목 순서 진단40805는 **실제 exit1**, 885수집/call/종료·884통과/1실패다. selection/order/raw events/report/JUnit·source1712 전후SHA/보존45를 대조했다. 원전수의 목표 allocation 사례는 정상으로 원래 초기 Finish 실패를 재현하지 못했다. 별도로 host-member 사례가 native 권한 확인 **전** `supply-begin`에서 거절됐다. source의 실패는 `source-request/pending/sequence1/finish_received=False`이며 begin 응답 이후 다음 메시지의 수신·해석 경계에서 실패했다. 그때의 EOF 여부·client의 정확한 errno는 기록되지 않았다. 원래 Finish 실패와 이 Begin 실패를 같은 원인 또는 이번 보정으로 해결됐다고 단정하지 않는다.

종료 감사기의 첫 실행은 실패 숫자와 상세 목록의 같은 `failures` 키 충돌로 TypeError였다. 원본 script/SHA와 시험 원문을 보존하고 v2에서 **상세 필드만 `failure_details`로 분리**해 대조했다. 감사기 오류를 pytest 실패/통과로 가산하지 않았다. 같은 출력 충돌이 있는 전수 감사기도 별도 v2로 준비하고 실제10765 종료 후에만 실행했다. 종료된10765·40805·4503·77545 및 이번 종료된 build/test/audit writer는 다시 poll/재실행하지 않는다.

이전 main/source1712의 원전수10765는 **실제 exit1**로 종료했다. 전체681파일 **21502수집/21502 call/21502종료·21501통과/1실패·오류/skip0**, worker8개 중7개 exit0/full-7 exit1이다. v2 감사5647은 actual exit0으로 raw collection/JSONL/report/JUnit ID/각 phase·원래 순서·source1712 전후SHA/보존45를 대조했다. 실패1개는 원래 allocation 사례의 초기 Finish 거절이며 정상 결과로 대체하지 않는다. 첫 local publication의 종료 대기 기록도 별도 snapshot으로 보존한 뒤 실제 종료 증거를 추가했다. **이21501통과는 수정 source1713의 전수 통과가 아니다.**

## 다음 개발·시험과 실제 수용

**b337ea0 main 통합 완료:** 커밋 후·통합 후 검토가 각각 actual exit0이며 branch/main source1713·보존45·현재244/이전157 참조 SHA를 확인했다. [통합 증거](../evidence/v0717-main-integration-2026-10-17.json). 이 문서 후속은 제품 소스 변경이나 추가 시험 통과가 아니다.

원전수와 순서 진단의 실제 종료·원문 대조를 완료했으며 원래 main source reader는 모두 종료했다. 보정의 검토·커밋/통합 후 **같은 후보·공식 offline native 설치물·닫힌 설치자 버전 계약까지 묶어 RC 소스를 고정**하고 필요한 관련 검증 뒤 전체 회귀1회를 수행한다. 과거 ARM/AMD64 설치물과 후보712는 보존하지만 변경된 native client의 수용 증거로 relabel하거나 가산하지 않는다. Python payload756은 그대로이고 native 입력38개 중 client1개 SHA만 바뀌었다.

이어 **P1-O3/R2**의 같은 build 실제 user GPU·독립 allocation/end/fence·전체 inventory/host FD-VMA·S1/raw/archive/headACK/current·기존 중앙 비영 정산/지원 다중노드·진척/ETA·중지/drain→동일 설치P2 offline/TLS/분리DB/migrate→owner bootstrap→check/API·CLI·worker/제한 자격/복구→P3 고정 지원 범위의 장애·upgrade·backup/restore/RPO·RTO/runbook/RC가 남는다. 조건을 줄이거나 Go/진단 통과만으로 첫 배포판 완료를 선언하지 않는다.

실제 원격 code·ELF 전달/host 설치/새 hook/RBAC·node 변경/클러스터·GPU·운영 회계 효과0이다. 거절된 전달의 우회·OS/설치 반복·새 회계기·선택 기능·Unknown 소급 해제는 없다. SQL001..062/uv.lock/원본11/동결45·native/서명 원문/dump·oldGap/Unknown180은 보존하고 DB35를 시작/연결/migrate하지 않았다.
