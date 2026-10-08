# v0.470 — 상속 kubelet frontend의 공식 실행·수명 연결

기준 `ce2ce344c64d1a5afd39cd40b68274ba31246a60`/schema062.
기존 pilot 보존·독립 신규 설치457의 P1→same P2→P3 기준을 유지한다.
이번은 로컬 제품 경로 구현이다. actual image/node455에는 재배포하지 않았다.
[현재 상태](status.md), [남은 티켓](../handoff/sol-development/04-remaining-work.md),
[검증](../evidence/runtime-kubelet-launcher-v0470-2026-10-09.json).

## 기존 실행을 준비하고, 원래 kubelet 요청으로만 실행

기존 공식 execution startup은 `execution.start()`로 Run/Create/Start를 선행하고,
kubelet frontend의 조립은 시험 fixture 안에만 있었다. 새 공식 `--serve-kubelet`은
기존 v3/v4 startup·원래 host runtime/daemon·같은 `OriginalGPUHostExecution`을 재사용한다.
기존 daemon 시작 뒤 `execution.prepare()`까지만 수행한다. GPU/CRI 작업을 kubelet 대신
선행 실행하지 않는다. 기존 ingress가 원래 명시 Pod/member에 고정된 요청만 처리한다.
원래 source/current/권한·native signed handler/journal·중앙 usage/release/원장/Credit은 그대로다.

공식 `runtime_gpu_host_runtime` 모듈에 다음 두 명령을 연결했다.

| 명령 | 수행 범위 | 수용하지 않는 의미 |
| --- | --- | --- |
| `--inspect-kubelet PRIVATE_INHERITED` | private 입력의 closed schema와 metadata digest | inherited FD/current·host/native/GPU 권위 검증 아님 |
| `--serve-kubelet PRIVATE_INHERITED` | 명시 actor·원래 FD/pins/ELF preflight→기존 runtime 준비→frontend/ingress | node primary 설치·whole-CRI 재시작·GPU 반환·정산 수용 아님 |

이 명령은 일반 shell에서 FD 없는 설정 파일만으로 설치를 만들지 않는다. 승인된 installer가
이미 보유한 실제 kubelet pidfd와 private AF_UNIX STREAM listening socket을 넘겨야 한다.
listener bind/discovery·새 kubelet 탐색·현재 hash 자동 recapture·Pod/member 자동 선택은 없다.

## 입력·현재성·최초 writable S1 전 검토

closed envelope profile은 `gpu-platform-original-kubelet-startup/v1`이며 정확히
`profile/startup/actor/kubelet/listener/frontend`만 허용한다.

- `startup`: 기존 execution v3 또는 execution이 있는 bootstrap v4; 선택적으로 기존 host-environment envelope다.
- `actor`: 명시 승인된 현재 생성 프로세스의 원래 `ShimIdentity`다. 재사용 PID/name/label 탐색이 아니다.
- `kubelet`: 이미 상속된 `fd`와 원래 전체 identity다. actor와 다른 PID·같은 boot/uid/gid다.
- `listener`: 이미 상속된 `fd`·descriptor dev/inode/mode·고정 path·private parent/socket pin이다.
- `frontend`: 승인된 Go ELF의 절대 path·SHA256·bounded timeout(0초 초과, 30초 이하)다.

입력은 private 파일 custody와 strict JSON을 사용한다. 실제 actor/pidfd·borrowed kubelet
pidfd 복제·socket descriptor/path/private pins·listener 상태·sealed ELF 검토가 첫 writable S1보다 앞선다.
입력 파일 교체·내용 변경·actor 변경은 기존 deny-only custody로 감지한다. 이 guard는 중앙의
현재 권한 검사나 native signed transaction의 원자성을 대체하지 않는다.

host envelope는 기존 subject/scope/access precheck와 기존 cgroup-view entry/restore를 그대로
호출한다. metadata inspect는 credential/host entry/S1/source를 열지 않는다.
새 host namespace 탐색·mount·CNI/권한 부여·credential/provider·회계·journal/key/SQL은 없다.
이번 신규 명령의 양성 orchestration 시험은 명시 TEST host/lifecycle port이며 실제 host entry 수용은 아니다.

## 한 번의 원래 sealed ELF spawn·낮춘 frontend 권한

`OriginalKubeletFrontend`는 prepared 실행 하나와 원래 creator/kubelet/listener를 빌린다.
기존 `sealed_binary` memfd를 사용하여 승인한 ELF bytes만 실행한다. 새 private socketpair 외에
endpoint를 만들지 않는다. 고정 Python bootstrap은 `/proc/self/exe -I -S -B`로 실행하며
shell/preexec/ambient 환경변수·임의 argv/provider가 없다.

원래 child pidfd를 먼저 확보한 후에만 stdin gate를 열어 Go를 exec한다. pidfd capture 실패는
gate EOF로 원래 bootstrap만 종료·wait/reap하고 numeric PID signal fallback을 하지 않는다.
spawn 시도는 한 번만 latch한다. 실패·부분 시작·종료 뒤 같은 owner가 replacement를 만들지 않는다.

실제 child의 E/P/I/A capability는 모두0, NoNewPrivs=1이다. bounding mask는 생성자에게서
상속한 원래 값과 같아야 한다. **bounding=0으로 주장하지 않는다.** NNP와 E/P/I/A0을 검토하며
새 SETPCAP/host 권한을 부여하지 않는다. 원래 부모 권한을 변경하지 않는다.
child parent/boot/uid/gid/namespace/cgroup/ELF·original pidfd와 socketpair를 검토한 뒤
bounded startup marker를 확인하고 기존 ingress를 연결한다. partial marker도 무기한 read하지 않는다.
실제 배포에는 같은 승인 release의 Python/Go 쌍과 대상 architecture가 필요하다.

frontend metadata `current()`는 원래 process/socket/local 실행 pins를 검토한다. 생성 요청은
기존 ingress/execution current gate를 통과한다. Owned/failed/철회 상태의 transport 관리를
소멸한 NewAdmission으로 다시 막지 않는다. 기존 정리와 signed 복구 조건은 그대로다.

## 종료·실패·Unknown 경계

SIGINT/SIGTERM은 supervisor stop 요청이다. 순서는 원래 frontend pidfd SIGTERM/terminal 확인→
기존 ingress lock drain→metadata thread 종료→기존 execution 서비스 drain→원래 daemon stop/close다.
native IO 진행 중 ingress를 강제 닫거나 빌린 S1/manager/host를 먼저 폐기하지 않는다.
child stop/drain 확인에 실패하면 원래 객체·custody·ExitStack을 deny-only 메모리 참조로 보존한다.
이 참조는 시작·자동 retry·native cleanup·정산으로 다시 쓰지 않으며 새 durable 상태 권위가 아니다.
프로세스 재시작 후의 판단은 기존 signed 이력/공동 Owned 복구 계약을 따른다.

frontend stop/close는 원래 metadata child/자체 FD만 정리한다. 빌린 creator/kubelet/listener는
닫지 않고 root/native/원장 효과를 발행하지 않는다. API404·Pod 종료·관측 누락·fixture·ACK·
timeout 또는 frontend의 종료를 GPU 물리 반환/fence/정산 권위로 해석하지 않는다.
확정 native 효과 뒤 frontend 유실은 zero-effect 증거가 아니다. 기존 Unknown/CAS/불변 이력을 보존한다.

## 검증 수준과 다음 필수 수용

실제 로컬 sealed Go ELF/HTTP2/Unix socket/pidfd/현재 `/proc` caps/NNP를 사용한다.
원래 source/creator 서비스/native/중앙 권한의 양성은 명시 TEST port다.
신규 CLI의 actor/pidfd/listener/sealed ELF preflight는 실제 로컬이며 host/runtime/서비스 orchestration은 TEST다.
이번 PostgreSQL/API/UoW 실행0·전용 새 /tmp PG parent empty·보존35DB/제품DB/클러스터 접촉0이다.
SQL001..062/uv.lock63·원본11/frozen45·native64·고정 descriptor/Go manifests·중앙 reader·역사 원문·직전 private17을 보존한다.

초기 frontend의 별도 socket pin을 coordinator TEST daemon override가 덮은 setup error1을
fixture에서 실제 socket dataclass로 보정했다. 제품 검증을 낮추지 않았다.
보정 frontend8 pass는 새 CLI 연결 전 시험이다. 초기 확장36 중 fixture 필드/JSON assertion 오류3,
통과33은 미수용이며, 보정36 pass도 최종 종료 경쟁 시험 추가 전 중간 결과라 합산하지 않는다.
최종 source hash에 대한 관련 회귀 결과와 전체 수집 수는 검증 자료에 별도 기록한다.

최종 관련12파일 **483 수집/실행/통과**(신규 frontend16/command21 포함·단일 안정화 실행·
fail/error/skip0·pytest301.05초/JUnit301.016초)다. 기존 outcome25/ingress50/query54/Owned64·
host execution92/stages50/execution startup18/legacy startup30/host runtime22/daemon41을 포함한다.
전체495파일 **13,342 수집만/전수 실행0**·installed product 수용0이다.
Ruff/format5/mypy3/고정 CRI descriptor·설계/OpenAPI/diff 검사를 실시했다.
native64/Go manifests/descriptor와 원래 중앙 reader는 전부 불변이며 별도 Go race 재실행 수를 주장하지 않는다.

1. **P1-O3 다음 개발·시험:** 독립 설치의 실제 사전 Pod/member wire와 상속 FD provision을 연결하고,
   effective scoped handler·같은 Python/Go 두 architecture artifact·CNI/NP를 현재 UID/boot/권한/TTL로 대조한다.
   이번 상속 launcher를 node primary/whole-CRI restart 수용으로 표시하지 않는다.
2. 같은 새 설치 actual GPU/source raw/head-ACK/current·철회/반환→같은 LWS 비영 기존 중앙 정산/claim·
   멀티노드→same P2 full offline/API·CLI·worker 사용자/실패/복구→P3 운영/RPO/RTO/RC·전체 회귀다.

기존 pilot/Unknown/source437/S1/PVC 보존·NET_ADMIN/NET_RAW 추가 미답변/적용0·동일 기존 승인 재질문 없음이다.
부분15-method server를 primary에 설치하거나 전역 RKE2/kubelet/containerd를 변경하지 않았다.
첫 배포판은 아직 미완료다. 선택 기능/목표 축소·완료한 설치 반복·근거 없는 날짜 확정은 하지 않는다.
