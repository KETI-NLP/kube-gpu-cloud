# v0.466 — 원래 CPU sandbox 참조의 실행 전 내구 기록·정리 전용 복구

기준 `728a34878e493bef38a61cbd6904b0f375c3a505`/schema062.
기존 pilot 보존·독립 신규 설치457 내부 P1→P2→P3 기준을 유지한다.
이번 runtime 코드는 로컬 구현이며 실제 설치 image/node455에 재배포하지 않았다.
[현재 상태](status.md), [남은 티켓](../handoff/sol-development/04-remaining-work.md).
[검증](../evidence/runtime-sandbox-host-recovery-v0466-2026-10-09.json).

## 누락과 수정

GPU는 기존 S1에 original signed bootstrap 참조를 기록하지만, CPU sandbox는
같은 owner 메모리의 first handler/receipt에만 연결돼 있었다. 전체 owner가 사라지면
원래 CPU 원문을 고정해서 찾을 참조가 없었다. 디렉터리 검색·새 해시 캡처·새 creator를
복구로 인수하는 대신, 원래 최초 factory가 기존 bootstrap을 retain한 직후 같은 S1에
`HostSandboxReference`를 내구 기록하도록 연결했다. deadline 설치·native Create 전에 끝난다.
기존 S1 SQLite/hash-chain/file pin/BEGIN IMMEDIATE를 재사용하고 SQL/schema/key/store를 추가하지 않는다.

참조는 profile·directory/pin·original bootstrap receipt·journal binding/public key·deadline plan·
original creator digest를 고정한다. 최초 기록은 daemon Known 이후·creator/daemon stop 및 GPU
inventory cutoff 이전에만 가능하다. 동일 참조 재조회는 metadata만 반환하고 충돌은 덮어쓰지 않는다.
원래 host factory에는 concrete `OriginalSandboxHostReferenceCapture`만 연결한다. 임의 callback은
claim 전에 거절한다. authenticated original caller 검증 전에 host current I/O를 실행하지 않는다.
기존 CPU legacy factory의 wire/서명 원문은 보존하지만, 참조 없는 과거 설치를 소급 등록하지 않는다.

참조 기록 중 실패하면 deadline/native로 넘어가지 않는다. 이미 소비된 원래 claim/bootstrap은
보존하며 새 claim이나 native 자동 retry를 만들지 않는다. commit 이후 ACK 유실이면 원래 기록은
남는다. commit 전 append 실패는 같은 트랜잭션을 rollback한다. 이는 allocation/physical/fence/정산 권위가 아니다.

## 원래 Owned 복구 경로 재사용

`restore_owned_sandbox`는 기존 S1의 정확한 참조와 원래 서명 bootstrap/source receipt/installer
descriptor를 확인하고, 명시 승인된 현재 actor로 기존 `InstalledSandboxCurrent`와
`runtime_bootstrap.restore(recovery_only=True)`를 조합한다. 원래 creator를 부활·대체하지 않는다.
원래 CPU dispatch flock을 취득할 수 없으면 실패하고, 부분 복구 reader/authority는 모두 닫는다.
S1은 빌린 원래 연결이며 닫거나 수정하지 않는다. context 종료는 native 종료나 GPU 반환이 아니다.

기존 dispatch가 signed recovery-only 상태에서도 최초 creator의 생성 lease를 요구하던 결함을
분리했다. **원래 preparation이 recovery-only이고 원래 dispatch mode pin도 recovery-only인 경우에만**
그 생성 lease를 호출하지 않는다. 원래 dispatch flock/mutex·target/source receipt/불변 history·
concrete installed native reader·현재 중앙 permission mask는 유지한다. live original 생성 경로의 lease는 그대로다.
복구 preparation의 lease callback은 무조건 거절한다. 새 긍정 lease/provider를 공급하지 않는다.

복구 session은 terminate/kill/delete와 fresh State만 기존 handler에 위임한다. 호출 전후 S1
snapshot/참조·현재 actor/reader/native/journal binding을 재검사한다. `current()`의 metadata pin
검사 자체는 permission grant가 아니며 실제 호출은 기존 중앙/native 권한 심사를 다시 거친다.
원래 installed reader의 root/bundle/ELF/namespace/OS access 조건은 낮추지 않는다.
Known 생성 응답의 기존 metadata 조회는 새 native 실행이 아니며 새 Create/Start·deadline 설치는
허용하지 않는다. 원래 Unknown을 새 owner·timeout·SQL로 해결하거나 native를 재실행하지 않는다.
누락/바뀐 원문·키·directory는 closed error로 거절하고 경로/예외 내용을 외부 응답으로 노출하지 않는다.

CPU sandbox만 복구한 것이 전체 GPU installation 복구는 아니다. 기존 closed GPU Owned graph와
같은 Pod/workload binding/group/generation/rank·공동 종료 순서를 연결하는 작업이 남는다.
새 creator/CRI ingress/kubelet 권한·observer/allocator/accountant를 만들지 않는다.
중앙 usage/release·원장·Credit·현재 권한/CAS/원자 회계·감사·Unknown 보존은 불변이다.

## 시험·실제 환경 경계

새 시험은 실제 로컬 PG/API/UoW/S1 SQLite·서명 bootstrap/키·flock·무해 ELF를 사용한다.
Root/current actor/PID1/OS/native process/원래 host positive는 명시 TEST다. actual GPU 양성이 아니다.
로컬 PostgreSQL은 새 `/tmp/gp466.7LSeQxGI/postgres-fixtures`만 사용한다. 보존35DB는 접촉하지 않는다.
최초 기록·원래 원문 reopen·동일/충돌 CAS 경쟁·commit 전 실패/후 ACK 유실·cutoff·서명 손상·
원래 owner lock·새 actor 정리·중앙 철회·새 source 없이 복구·Unknown native 재실행 차단을 시험한다.
신규2파일47 수집/실행/통과(CPU28/journal19)·검토 후 concrete session/원래 handler-ref 대조를
명시화한 영향 범위의 별도 재검증이다. 관련15파일557 고유 case를 수집/실행/수용했다.
주 실행은475 pass/82 Go oracle setup error다. 기존 offline mod cache/private build cache를
명시한 중간 재실행은82 AF_UNIX path-too-long setup error였다. 새 짧은 pytest basetemp
`/tmp/g46.hwpFvs`에서 같은82 case를 재실행해82 pass·fail/error/skip0을 확인했다.
실패 case ID와 최종 재실행 ID가 정확히 같고475개와 겹치지 않음을 audit로 대조했다.
**단일557-all-green 실행은 아니다.** 신규47 재검증은 그557에 포함되므로 합산하지 않는다.
setup 환경을 보정했으며 제품의 path/pin/caller/current 권한 gate는 낮추지 않았다.
초기118 중22fail/96pass·중간 중단155 중3fail/152pass·별도 진단은 원문 보존·최종 수에 미가산이다.
초기 installed/central wrapper 구분·dead creation lease·누락 원문의 closed error를 보정했다.
전체490파일13,234는 수집만/실행0·installed product 수용0이다. 앞선46 설명은 마지막 caller
시험 추가 전 수집 수이며 최종 신규47이 정확하다. Ruff/format10/mypy7/고정 descriptor·
설계/OpenAPI/diff 검증·SQL/lock63·원본11/frozen45/history/직전 private19/native64 전부 보존이다.
Go race는 이번에 재실행하지 않았고 실제 Go TEST oracle/Unix/커널 회귀와 구분한다.
새 PG는 종료/temporary DB directory 제거·전용 parent empty를 확인했다. pytest 원문 fixture는
private retained directory로 옮겨 보존했고 삭제하지 않았다. 보존35DB/actual 제품DB 접촉0이다.

actual RO 진단은 기존 정확한 두 node UID/boot/Ready·toolkit DS/Pod UID/container·RO `/host`를
전후 대조했다. helper view의 kubelet/rke2 public endpoint/config flag만 읽고 arbitrary cmdline/
환경/설정 원문/자격은 출력하지 않았다. 두 view에서 matching comm2개·public flag0이므로
그 view만으로 primary endpoint를 검증하지 못했다. 분리 argv 표기도 동일했다. 노드 장애·GPU 부재를 추정하지 않는다.
초기 private parser의 awk 구문 오류와 flag 없음은 별도 실패 원문으로 보존한다.
Pod exec는 읽기 진단뿐이며 resource/host/config/DB/GPU/source/자격 변경은 없다.

이어서 [공식 node-proxy configz 읽기](https://kubernetes.io/docs/tasks/administer-cluster/kubelet-config-file/)로
두 고정 node의 공개 configuration 세 필드만 추출했다. 2026-10-08 15:25:44 UTC의
두 node/boot/Ready·helper UID/container 전후 검사에서 같은 primary
`unix:///run/k3s/containerd/containerd.sock`과 `systemd` cgroup driver를 확인했다.
원문 설정/자격은 보존·출력하지 않았고 node-proxy GET2개·추가 Pod exec0·변경0이다.
이는 새 scoped handler 설치/두 architecture artifact/CNI·NP/native 권한이나 LWS/GPU 실행 양성이 아니다.

## 다음 필수 구현·수용

1. **P1-O3:** 이번 CPU 참조 복구와 기존 closed Owned GPU graph를 같은 원래 실행으로 조합하고
   공동 종료·부분 실패·권한 철회·경쟁/재시작을 시험한다. 전체 owner 복구/CRI 오류 응답·
   사전 Pod/member actual wire·상속 런처/caps/NNP를 연결한다.
2. primary endpoint/cgroup driver는 위 RO로 확인했으나 scoped handler/effective runtime 설정과
   두 architecture artifact/CNI·NP는 아직 수용되지 않았다.
   승인된 정확한 hostPID/RO view와 현재 UID/boot/권한/TTL로 필요한 공개 설정만 검증한다.
   기존 승인 범위는 재질문하지 않는다. NET_ADMIN/NET_RAW는 추가 미답변/적용0이다.
   부분15-method server를 primary에 설치하거나 독립 namespace 승인을 전역 RKE2 변경으로 확대하지 않는다.
3. 같은 새 설치의 실제 image/policy/placement/route/network→FIRST/native/독립 source→GPU raw/
   head-ACK/current·철회/반환→같은 사용자 LWS 비영 중앙 정산/claim·멀티노드→same P2/P3/RC·전체 회귀다.

첫 배포판 미완료·완료한 설치/빈 metadata 반복·선택 기능·목표 축소·근거 없는 날짜 약속 없음이다.
