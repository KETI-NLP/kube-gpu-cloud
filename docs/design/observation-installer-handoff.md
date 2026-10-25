# 공식 설치의 관측 listener/TLS handoff

2026-10-25 · v0.829 후속 / schema064 · 기준 `780dfa76`.
[검증 기록](../evidence/observation-installer-handoff-2026-10-25.json) · [직전 daemon 수명](observation-daemon-lifetime.md).

## 연결한 경로

기존 `OriginalKubeletManager`의 gated child에 원래 관측 listener를 전달한다.
새 runner/FDstore/권위·자격·센서/source·회계기를 만들지 않고 기존 private 설치 입력,
`_Custody`, `ExitStack`, `OriginalObservationLifetime`과 first-start 경로를 재사용한다.
`observation_control`이 없으면 관측 자원을 열거나 전달하지 않는다.

새 `retain_installation`은 이미 검증한 원래 installer/primary/kubelet 뒤에서만 호출된다.
같은 TLS CA/certificate/key 경로·해시를 기존 custody에 보존하고, 기존 lifetime으로 이미
listen한 nonblocking TCP FD의 duplicate와 정확한 TLS bytes를 검증한다. partial 자원을
stack에 먼저 보존하고, TLS 파일 교체나 공유 OFD의 blocking 전환을 재채택하지 않는다.
같은 관측 TLS 경로는 다시 보존하지 않지만 `custody.current()`의 새 읽기는 유지한다.
**관측 보존의 FD 증가0**이며 기존 preflight의 별도 daemon-config 보존까지 증가0이라고
주장하지 않는다. 새 bind/listen·키 발급·파일 수선/권한 변경은 없다.

`_first_resources`가 같은 검사를 수행하므로 `OriginalFirstKubelet`의 최초 활성화 기록/
route 변경 전에 잘못된 관측 입력을 거절한다. manager는 자기 stack에 duplicate를 계속
보유하고, 기존 5개 `pass_fds`에 그 duplicate 하나만 추가한다. TLS 파일 FD/키 내용은
보내지 않는다. child의 기존 private 입력에서는 **listener FD 번호만** 보유 duplicate로
바꾸며 target/source/peer/TLS/정책과 parent 선언은 그대로다. 평문 startup과 명시된 host
envelope 두 형식을 처리하고, stdin gate 전에 원래 custody/current를 다시 검사한다.

child는 기존 first-start에서 FD/TLS를 다시 검증하고, 실제 첫 Node가 생기면 직전 구현의
동일 서비스 수락기/current/두 관측 명령에 연결한다. metadata publication ACK는 원래
FD 사본 보존일 뿐 Native/GPU/Ready/물리 반환/정산 권위가 아니다. 누락된 FD·ACK 유실을
새 child 재시작·새 source·새 Node로 복구하는 경로는 추가하지 않았다.

## start/close 경쟁 보정

검토에서 `start`의 Popen 진입 중, `self.child`가 아직 게시되지 않은 순간 다른 스레드의
`close`가 stack/관측 duplicate를 버릴 수 있음을 실제 로컬 경쟁 시험으로 재현했다.
`close`에 **기존 start/stop RLock**을 사용해 같은 시작 시도와 직렬화했다. 새로운 상태,
timeout, Ready/자격 전제조건을 정리에 더하지 않는다. child가 live/uncertain이면 기존
close 거절을 유지하고 원래 자원을 보존한다. PID는 lock 전에 검사한다.

기존 단회 start/gate·원래 pidfd stop·불변 leaf·ACK 유실 뒤 사본 보존·원래 종료 관측을
유지한다. 원래 socket/primary/kubelet이나 역사 Raw/Gap/Unknown/Credit/slot은 해제하지
않으며 parent/child 종료·FD 정리·ACK를 물리 반환으로 해석하지 않는다.

## 실제 실행한 시험

최종 같은 **4331파일 SHA**, 관련 **10개 전체 파일 304수집/304실행/304통과(신규13)**,
912phase·원래 pytest 프로세스2개 exit0이다. 신규13은 pytest44.44초, 기존291은
423.60초이며 부모 wall 시간은 검증 JSON에 별도로 보존했다. 경고는 각각2건이다.
전체 프로젝트 수집·전수 실행은0이며 이전 소스의 통과를 합산하지 않았다.

신규13은 실제 로컬 TCP/TLS bytes·원래 gated Python child·Unix/pidfd/SCM_RIGHTS·Go
metadata 경로를 사용했다. 전달 duplicate만 추가/원래 숫자 FD 소멸 뒤 전달·누락 시
publication 전 거절·순수 inspect·관측 TLS 경로의 중복 FD 보존 방지·동일 bytes라도
inode 교체 거절·blocking drift·ACK 유실·16경쟁 단회 시작·host envelope의 거절·최초
활성화 전 TLS 변경 거절·start/close 경쟁 보정을 검증했다.

child의 metadata publication 뒤 Native/S1 수용은 거절/exit1이며, host envelope도 실제
host 진입 거절의 음성 시험이다. 긍정 host/bootstrap/native/GPU·실행/중앙 포트는 TEST다.
실제 클러스터나 원래 user/source/first Node가 성공했다는 증거가 아니다. 기존291은
직전 관측 수명26·manager32·first driver28·preflight34·resources44·whole42·checked
activation26·command21·FD custody38이다. 로컬 S1/outbox/API 시험도 실제 pilot/GPU
수용으로 올리지 않는다. 실제 노드·RBAC·서비스·source·DB·listener 설치/rollout은0이다.

초기10실행은8통과/TEST 기대값2실패였다. 기존 daemon-config FD 보존을 관측 증가로
계산한 기대값과 JSON canonical 정규화 전후 비교를 보정했다. 그 뒤 같은 이전 소스의
303통과를 보존했지만, 추가 경쟁 재현1실패에서 실제 close 결함을 확인했다. 이를 고친
최종304만 현재 통과 수다. 초기/중간 결과는 collection/log/phase/exit/SHA로 별도 보존했다.

최종 새 `/tmp` PostgreSQL1개 종료·잔여 postmaster.pid0, Ruff check/format4파일·제품3
mypy·diff 검사가 통과했다. 감사58참조와 전후 SHA·원래 collection/JUnit/phase/exit를
검증 JSON에 연결했다. SQL001..064·uv.lock·원본11·동결45를 대조했고 보존35DB 접근0이다.
이번 실제 cluster 읽기/exec/설치/전환은0이며 제품 수정은 아직 배포하지 않았다.

## 다음 필수 개발·시험

P1-O3/R2: 실제 primary installer frame에 승인된 listener/TLS/명시 위임 입력을 공급해
같은 원래 daemon/첫 Node/user/source/S1의 종료 Raw→archive/headACK·응답 유실·재전송·
재시작/current를 fresh actual로 수용한다. 적격 exact580의 완전 allocation/backing/
공유·위임/지연/firmware·독립 end/fence composite는 여전히 미수용이다. 단순 FD 전달과
child/native 거절은 이 권위를 대신하지 않으며 새 source로 과거 Gap을 소급 증명하지 않는다.

기존 중앙 실제 비영GPU/LWS 정산·지원 다중노드 학습/추론→동일P2 공식 offline/TLS/
분리 DB 역할·API/CLI/worker 사용자 여정/복구→고정P3/RC·최종 전체 회귀는 필수다.
완료 actual64/공급/반입/CAS·ALL/reset 반복이나 oldGap/Unknown/Credit/slot 우회 없이
남은 실제 수용을 진행한다. 선택 기능으로 범위를 늘리지 않는다. **첫 배포판 미완료**다.
