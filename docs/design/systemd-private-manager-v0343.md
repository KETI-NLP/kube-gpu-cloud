# v0.343 — 원래 PID1의 동일 연결 deadline 판독

2026-10-06 KST, 기준 `b65d0a4`, DB schema062.
[검증](../evidence/systemd-private-manager-v0343-2026-10-06.json),
[현재 상태](status.md), [필수 남은 작업](../handoff/sol-development/04-remaining-work.md).

## 목적과 완료 경계

P1-O3의 실제 native producer는 OS 응답의 출처와 독립 집행을 구분해야 한다. 기존 판독기는
`busctl` 결과를 소비하므로 별도 소켓의 peer를 확인한 뒤 다른 연결에서 응답을 받는 방식으로는
응답 출처를 묶을 수 없다. 이번 구현은 원래 승인된 PID1의 **검증한 연결 자체**에서 기존 deadline
판독을 수행하는 필수 전송 의존성이다. 다른 D-Bus 클라이언트/회계기/원장/자격 체계를 만들지 않는다.

`PrivateSystemdManager.reader()`는 기존 exact `SystemdDeadlineReader`를 반환한다. 같은 plan의
reader를 기존 installer/gate 입력으로 사용할 수 있지만 first/restore의 concrete native permission/
ownership/source producer와 signed 설치 descriptor는 아직 미완료다. 이번 모듈을 추가했다고 기존
callback 의존성을 제거했거나 actual pause/GPU 실행을 수용했다고 표시하지 않는다.

## 입력·신원·연결

- 설치자가 독립 승인한 manager ELF SHA, 원래 `ShimIdentity`, 절대 OS 라이브러리 경로와 SHA를
  모두 명시한다. PID1/parent0/UID·GID0/원래 boot·namespace를 대조하지만 UID0나 읽은 SHA를 권한으로
  사용하지 않는다. 관측한 설치 파일의 SHA와 실제 PID1 실행 이미지의 검증은 별개다.
- 고정 `/run/systemd/private`와 root-owned parent/socket을 nofollow로 대조한다. 이 연결의
  `SO_PEERCRED`와 `SO_PEERPIDFD`를 원래 PID1의 held `KernelProcessHandle`에 묶는다. stream 미지원,
  peer-pidfd 미지원/거절, user/container manager, UID/GID/namespace/boot/exec 교체는 거절한다.
- 승인한 root-owned ELF를 열린 inode에서 검증·로드한다. loader override는 거절한다. OS 코드와
  종속 라이브러리까지 승인된 installer 프로세스가 전제이며 Python/argv/UID의 코드 출처를 새로
  증명하는 모듈이 아니다. 한 프로세스에는 한 승인 library를 유지하고 loader FD를 코드 수명 동안
  보유해 `/proc/self/fd/N` 재사용에 의한 dlopen cache 혼동을 피한다.
- sd-bus에는 **이미 검증한 stream의 duplicate FD**를 넘긴다. 원래 socket과 peer pidfd를 보유하고
  요청 전후 kernel 신원을 재확인한다. 별도 `busctl` 실행·주소 재접속·peer 검색·긍정 callback은 없다.

FD 소유권과 직접 peer 모드는 기존 OS API를 사용한다.
[systemd sd_bus_set_fd](https://raw.githubusercontent.com/systemd/systemd/main/man/sd_bus_set_fd.xml),
[직접 연결 모드](https://raw.githubusercontent.com/systemd/systemd/main/man/sd_bus_set_server.xml).
C boolean은 int로 읽고 빌린 string은 길이를 확인한 뒤 bounded copy한다.
[공식 읽기 계약](https://raw.githubusercontent.com/systemd/systemd/main/man/sd_bus_message_read.xml),
[공식 C 선언](https://raw.githubusercontent.com/systemd/systemd/main/src/systemd/sd-bus.h).

## 닫힌 읽기 계약·실패·복구

원래 plan의 anchor/stop/timer 세 이름에 대한 `GetUnit`과 기존 reader/installer가 이미 소비하는 고정 property만
허용한다. 반환 path를 이름별로 pin하고 alias/교체, 다른 unit/path/interface/property/destination,
변경 method나 추가 argv를 거절한다. 실제 호출은 `Properties.Get`이며 외부 argv를 실행하지 않는다.
기존 `typed()`의 canonical JSON·65536-byte consumer 계약과 s/o/b/i/u/t/ay 및 두 struct-array 형식을
재사용한다. string copy 4096 UTF-8 bytes, byte-array16, struct-array4, argv32를 넘으면 거절한다.
이는 sd-bus의 wire 수신 전체를 65536 bytes로 제한했다고 주장하는 계약은 아니다.

동일 연결은 RLock으로 직렬화하고 현재 process/plan/policy/원래 socket/peer/bus identity를 pin한다.
method call은 5초 제한이며 응답 유실/서명 형식 변경/peer 변경/부적격 query에는 연결을 닫고 uniform
error만 반환한다. 단, 인증된 원래 peer의 정확한 `GetUnit` `NoSuchUnit`은 현재 신원을 재대조한 뒤
기존 pin과 연결을 보존한다. 다른 Known/Owned unit 읽기까지 막지 않으며 absence를 성공/반환으로
바꾸지 않는다. stop helper의 Result/ExecMainStatus/ExecMainExitTimestamp도 기존 installer와 공유한다.
그 밖의 오류 후 자동 재접속/원래 unit 재생성은 없다. 설치자가 같은 원래 manager 신원과
plan으로 새 reader를 명시적으로 열어도 새 native custody나 원장을 만드는 것이 아니다.
PID1의 exit·404·EOF·unit 없음은 GPU 반환/fence/Unknown 해제의 근거가 아니다.

기존 reader/gate의 `independent_deadline_verified`, allocation, physical release, settlement ceilings는
그대로 false다. 실제 독립 OS 집행 검증은 원래 kernel/unit/custody, concrete native 권한과 함께 별도로
수용해야 한다. source ACK·설정값·서명·이 transport의 성공을 그 bit로 승격하지 않는다.

## 시험·현재 환경

고정 source2, 관련18파일/6개 비중복 shard와 전체371파일9,136 **수집만**을 구분한다. 최종 실행/통과/
static/offline/보호/종료 수치는 연결된 검증을 따른다. 새71은 기존 reader의 CPU/GPU plan·false ceilings,
원래 신원 교체8가지·읽기 중 철회·잘못된 peer/stream/boot/namespace·kernel option 거절·외부/변경 query
거절·alias·원래 설치 객체 교체·32경쟁·실제 OS codec의 전 형식/한도·실제 stream 요청/응답 유실/variant
교체·duplicate FD 소유권·approved library pin·stop helper 읽기·정확한 NoSuchUnit/철회 구분을 검사한다.

실제 로컬 OS codec/소켓 쌍/FD와 **TEST PID1·root·unit metadata 양성**을 분리한다. TEST 환경의 loader
변수 제거는 이미 로드된 종속 코드의 provenance를 증명하지 않는다. 초기 private fixture의 54실행/
40통과/미기동 TEST bus 실패14, 보완54통과, 확장59통과, 65실행/64통과/TEST loader 환경 실패1,
보완65통과·CPU 보강 후 첫 고정본 `/tmp/gp343final.7xNGk3Px`의 748통과·최종 보완 전용71통과의
JUnit은 보존하고 최종 합계에서 제외한다. 최초 748 고정본 종료 후에만 stop-helper/semantic absence를
보완했다. 최종 `/tmp/gp343accept.MRcZRihK`0700의 고정본/종료 증거를 우선한다.

동일 실제 fixture 호스트(PID1 systemd)에서 현재 UID1000, root-owned private socket0700/parent0755,
설치 OS ELF를 읽기 전용 확인했다. 비대화 sudo는 사용할 수 없다. 이것은 개발 fixture 호스트의 조건이며
실행 클러스터의 권한·노드 가동 상태가 아니다. actual PID1 양성 query·OS 집행·pause/runc·GPU/pilot/
RC 수용은 실행하지 않았다. host unit/cgroup/권한/node/GPU/Secret/managed DB·보존35DB 변경0다.

## 다음 필수 묶음

최종 관련 수집/실행/통과 **753/753/753**, 실패/오류/건너뜀0이며 71/332/64/46/140/100 모두 terminal
exit0다. 새71은 포함한다. Ruff/format2/mypy1·fresh offline wheel7/dependency31/console27·wheel-only
10module/575payload와 private contract4module·보호를 확인했다. 같은 actual fixture host의 이번 pytest/
새 /tmp PG/native 잔여0·무관한 pytest 관측1/변경0다. 전체9,136은 수집만이며 전체 RC 실행은 아니다.

P1-O3: same first/restore의 credential-free signed 설치 descriptor와 concrete native permission/
ownership/source producer를 이번 고정 peer transport, 원래 State/process/kernel custody와 결합한다.
현재 중앙 AND·Owned/Known·원래 Unresolved를 유지하면서 실제 승인된 isolated pilot의 독립 기한 집행,
client lifetime/manager 복구·철회/경쟁/부하·자연 Begin/Finish를 검증한다. 기존 import/relay/archive
승인을 host-wide systemd/cgroup/plugin 변경 권한으로 자동 확대하지 않는다. 현재 환경/영향을 대조한다.

그 뒤 actual GPU allocation/fence/Open·사용자 LWS 비영 정산·다중 노드 학습/추론/진척·ETA/중지/drain,
같은 offline P2 공식 API/CLI/worker 여정, P3 실제 장애/upgrade/backup/restore/RPO/RTO·고정 전체 RC가
필수다. 전송 의존성 완료를 전체 native producer나 첫 팀 배포판 완료로 바꾸지 않는다.
