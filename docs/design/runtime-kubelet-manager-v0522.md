# v0.522 — 원래 frontend의 부모 manager와 제품 자식 기동

기준: `7048a1c` / v0.521 / schema062. [검증](../evidence/runtime-kubelet-manager-v0522-2026-10-11.json).
v521 FD publication을 실제 부모가 생성한 제품 자식의 공식 first serve에 연결한다.
이는 **로컬 metadata custody 구현**이며 actual pilot 설치·native 기동·GPU 수용이 아니다.

## 계약과 구현

`runtime_kubelet_manager.OriginalKubeletManager`는 이미 승인된 installer SELF의 내부 Python API다.
새 CLI/service/PID1 FDstore·자동 재시작·일반 프로세스 runner를 만들지 않는다.
원래 kubelet의 독립 보유 `KernelProcessHandle`, 원래 primary wire/server pidfd와 private `_Custody`를 요구한다.
공식 v4 입력과 `check_first_inputs`를 검사하며 signed creator/S1/원문을 수정하지 않는다.

첫 시도 latch를 bind/spawn 전에 잠근다. 같은 declared listener 부모에 0600 SEQPACKET control socket을 만들며 기존 leaf는 지우거나 채택하지 않는다.
고정 interpreter/제품 bootstrap만 `-I -B`로 실행한다. 임의 command/env/callback·shell·preexec는 없다.
자식은 NoNewPrivs=1을 설정하고 stdin gate에서 대기한다. 부모는 자신이 생성한 Popen 자식의 pidfd를 즉시 열어 원래 kernel 신원을 확인한다.
원래 부모 PID·boot·uid/gid·interpreter SHA·cgroup·namespace와 I/A=0 및 실제 capability envelope를 확인한다.
이는 **interpreter 신원** 확인이지 설치된 Python code provenance나 native 권위의 증명이 아니다.
제품 공급물의 coherent wheel/capsule 검증은 실제 설치 전 별도로 필요하다.

부모는 최초 입력의 actor만 실제 자식으로 선언하고 publication FD/원래 manager 신원을 추가한다.
O_EXCL/NOFOLLOW/CLOEXEC, 0600, file/parent inode 재검사와 file/dir fsync로 private 입력을 생성·보유한 뒤 gate를 연다.
실패 시에도 stdin을 닫아 gate EOF로 거부한다. pidfd 확보 실패를 numeric PID signal/discovery로 우회하지 않는다.
자식이 원래 unconnected endpoint로 connect하므로 actual peer pidfd는 자식이다. 부모의 socketpair peer를 자식으로 해석하지 않는다.
원래 control parent/leaf·actual kernel peer를 검사하고 v521 closed publication/SCM_RIGHTS를 사용한다.
listener·kubelet pidfd·primary server pidfd copies는 ACK 전에 보존한다. ACK 유실·첫 실패는 재전송/새 producer 채택을 허용하지 않는다.

제품 자식은 공식 `--serve-kubelet`의 기존 current/private custody/first startup 경로를 실행한다.
내부 typed `original_kubelet` 인자는 v4 first serve에만 허용하며 route handoff와 혼용하지 않는다.
optional route_directory는 기존 transition handoff 경로를 그대로 사용한다. native/current/S1 검사를 낮추지 않는다.
publication 성공은 native readiness가 아니다. 이 로컬 호스트에서 실제 rootful preflight가 거부되어 첫 writable S1 전에 exit1이다.

부모는 producer 종료 후에도 원래 FD copies를 보존한다. 기존 v520 recovery가 같은 primary 서버의 fresh wire를 사용할 수 있다.
`observe`는 original raw pidfd inode/type/fdinfo/poll과 own Popen만 확인한다. exit는 metadata process 종료이지 물리 반환이 아니다.
`stop`은 own known producer에 한 번의 pidfd SIGTERM만 시도한다. 불확실한 signal을 재시도하거나 SIGKILL로 확대하지 않는다.
live/uncertain child의 `close`는 거부한다. terminal close는 own copies만 닫고 borrowed 원래 객체·private 파일·socket leaf는 보존한다.
부모 손실을 새 부모/PID 탐색/새 first producer로 복구하지 않는다. 실제 설치 수명·Owned 복구 연결은 남아 있다.

## 시험 수준

신규15는 실제 로컬 Unix/kernel/pidfd/SCM_RIGHTS·isolated 제품 자식·공식 first serve·권한 부족 거부를 실행한다.
32 start 경쟁, 기존 leaf/private 입력 보존, gate EOF, pidfd 확보 실패, ACK 유실, 원래 custody 변조,
unknown signal 단일 시도/live close 거부, raw pidfd 교체 거부, typed 인자/profile/혼용 거부를 포함한다.
bootstrap/native 선언·primary backend는 TEST다. sleeping producer를 사용하는 stop 시험도 TEST이며 실제 kubelet signal0이다.
실제 cold 제품 자식에는 native/current 긍정 주입0이다. native 긍정·실제 pilot endpoint·GPU·allocation/fence/정산 성공은 주장하지 않는다.
초기14 passed/teardown error2는 fixture가 이미 닫힌 manager를 재관측한 오류다. fixture만 보정했고 제품 close 거부는 유지했다.
후속 focused14 통과는 final15/관련544 결과와 중복 합산하지 않는다.

관련16파일과 신규15를 포함한 최종 세 분할은 같은 source SHA/고유 case를 대조한다. 전체 수집은 전수 실행과 구분한다.
PostgreSQL fixture 의존성이 없는 묶음이다. 보존35DB·기존 pilot DB 접속/기동/migrate0이며 fresh PG 기동을 주장하지 않는다.
SQL001..062/uv.lock·native70·원본11/frozen45·signed history·직전 private99는 보존한다.

## 미완료와 다음 필수 작업

이번 실제 cluster GET/mutation·host exec/변경·GPU·source CAS·제품DB 연결0이다.
마지막 actual v513/image512는 역사적 기록이며 다음 효과의 현재 권한 lease가 아니다. 개발 v522 미설치다.
다음은 coherent offline 공급물·actual group/Pod selector·독립 opaque와 실제 installed manager/원래 FD 수명을 연결한다.
승인 scope/UID/boot/current 권한/primary feature/영향을 효과 직전에 재검사하고 workstation1 checked first whole/조건부 원복을 수행한다.
양 arch CNI/NP·GPU·독립 allocation/fence/raw/headACK/current/물리 반환·기존 중앙 비영 usage/release·원장/Credit 정산·멀티노드가 남는다.
이후 같은 P2 공식 offline/API·CLI·worker 사용자/장애·복구, P3 운영/runbook/RC/최종 전수 실행으로 마친다.
추가 회계기·Unknown 강제 해제·선택 기능·종료 조건 축소는 없다. 첫 배포판은 아직 미완료다.
