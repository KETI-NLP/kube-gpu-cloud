# v0.364 — 새 source 생성 전 기존 native 접근 검사

2026-10-06 KST, 기준 `20b7036`, DB schema062.
[검증](../evidence/runtime-installer-admission-access-v0364-2026-10-06.json).

## 문제와 구현

v363의 hostPID/Unconfined/SYS_CHROOT·SYS_PTRACE·SYS_ADMIN 조합은 실제 original cgroup view·kernel
installer capture·Cap0 daemon Version에 충분했다. 그러나 rootful CPU native admission의 기존
`ADMISSION_CAPS`는 다른 집합이다. source/service가 먼저 listener/record를 만들고 native first에서
늦게 접근 거절되는 일을 줄이기 위해 동일 검사를 최초 생성 전에 재사용한다. 새 권한 조건을 더하거나
기존 Root/capability/current/서명/중앙 검사 및 cleanup 경계를 완화하지 않는다.

`OriginalSandboxInstaller.admission_access()`는 foreign process/installer policy를 먼저 검사한 뒤
기존 invoking-thread E/P/B capability mask·original controller held kernel handle·thread namespace·
hash-pinned sealed ELF·original Root directory/pin을 확인하고 kernel/capability/policy를 다시 검사한다.
자신이 연 handle/FD만 닫고 예외를 기존 `InstalledSandboxCurrentRejected`로 감춘다. BaseException
중단에도 held controller FD는 닫는다. 결과는 None이며 positive current/lease/authority가 아니다.
기존 constructor/fields/identity/resolve·signed native descriptor·journal/key·회계 경로는 유지한다.

`OriginalSandboxService`의 최초 construction에서 같은 original creation lease 아래, 네 listener의
첫 bind **전** 이 검사를 한다. metadata worker start/restart/current/stop/close에는 넣지 않는다.
이미 소유한 custody의 정리·복구를 fresh NewAdmission 권한으로 막지 않는다. native first는 여전히
별도의 실제 caller·current/source·중앙 AND·OS deadline/서명/원장 검사를 반복해야 한다.

## 실제 node 검사 — source/native authority 아님

현재 subject/cluster/system namespace·두 node UID/boot/Ready·원래 workstation1 helper UID와 read-only
host mount를 전후 확인했다. helper의 권한·mount를 변경하지 않았고 setns/RW 우회·daemon 재기동·
source/listener/Task.Create·OS unit/GPU 요청·host 파일 쓰기는 0이다. 원래 view임을 먼저 검사해서
`OriginalCgroupView`의 namespace 변경도 0이다. 실제 node 설치의44artifact와 root/state를 보존한다.

새 공식 wheel의 exact view/installer 두 module을 node Python에 메모리 로드했다. site-packages는
9b8e9c8 payload 그대로이며 actual 제품 image는350이다. 최신 제품 전체 node upgrade가 아니다.
같은 원래 kernel/PID1/controller와 실제 prefix/root를 읽어 다음 두 경우를 확인했다.

- 임시 Python process의 E/P capability를 승인된 세 개(0x2c0000)로 낮추면 기존 mask0x82401eb가 부족해
  source/listener 생성 전에 typed 거절한다. 부족한 bit는0/1/3/5/6/7/8/27이다.
- unchanged read-only helper의 실제 기존 E/P/B 집합(0x1ffffffffff)은 효과 없는 접근 검사만 통과한다.
  이는 native 실행 승인이나 중앙/source/OS/allocation/fence 권위가 아니다.

양쪽 original terminal exit0·원래 view/held FD close·44artifact 보존을 확인했다. helper의 기존 권한을
실제 CPU 실행 권한 확장의 승인으로 해석하지 않는다. 이후 실제 native 시험은 전용 runtime의 실행
capability/creator/source/OS 변경분을 기존 격리 pilot 승인과 구체적으로 대조해야 한다. 이미 승인된
original-view 조합을 다시 묻는 작업이 아니다. API404/Pod 종료/관측 누락/metadata는 GPU 반환이 아니다.

## 시험·보존 및 다음 필수 작업

신규16은 명시적 TEST Root/capability/kernel projection과 실제 disposable FD/ELF를 사용한다.
E/P/B 부족의 early deny·kernel/view/incarnation·binary/root pin·I/O 중 capability/view/policy drift·
중단·foreign process·32경쟁·FD 보존을 검사한다. service 신규2는 모든 listener/record 이전 거절과 capability
유실 뒤 metadata worker restart/close·원래 record/inode 보존을 검사한다. 실제 authority 양성은 아니다.
최종 고정 소스의 실행/수집/통과·최초 fixture 오류·공식 offline 설치·보호/문서 검증은 연결 JSON을 따른다.
최초 access114 중99통과/15 fixture 준비 오류는 TEST view가 getuid(0)를 projection한 상태에서 실제
UID1000 disposable root pin을 잡으려다 생긴 것이며 제품/native 시험 실패가 아니다. 모든 최초 original
terminal 뒤 TEST 소유자를 실제 disposable inode owner로 분리하고 경쟁1을 추가한 뒤 최종 재수집했다.
최초 wheel driver도 system Python의 product import 준비 오류로 실패했고 새 private output/동일 제품
소스·올바른 fixture interpreter로 공식 설치를 완료했다. 최초 collection/원문/부분 wheel은 보존한다.

보존35DB를 시작/migrate하지 않는다. 필요한 로컬 API/DB 시험은 새 /tmp PostgreSQL만 사용한다.
SQL001..062/uv.lock·원본11·동결45/native59/history·원래 node 설치/log/receipt·capsule/cache를 보존한다.
Unknown/Credit/slot 해제·새 journal/key/중복 회계기는 없다. private 원문은 /tmp에 보존하지만 휘발성
저장이므로 배포 수용에는 운영 보존 위치로의 이관도 필요하다.

다음 필수 P1-O3은 same 중앙 LWS/source/sole creator/CNI/original native/OS/기존 signed first/restore를
actual 전용 runtime에 연결하고 full CPU/absolute deadline/단절/전체 manager 복원/철회/경쟁/부하를
검증하는 것이다. GPU allocation/fence/Open·같은 LWS 비영 중앙 usage/release·원장/Credit 정산과
멀티노드 결과/진척/ETA/중지/drain → 동일 offline P2 공식 사용자 여정 → P3 실제 복구/RPO/RTO·
고정 전체 RC가 뒤따른다. 기존 중앙 current/CAS/멱등/불변 이력/원자 회계·감사는 그대로다.
이번 early failure 검사를 사용자 실행/독립 fence/첫 팀 배포판 완료로 바꾸지 않는다.
