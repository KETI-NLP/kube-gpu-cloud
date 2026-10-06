# v0.368 — 격리 Pod의 실제 native 접근 조건 확인

2026-10-06 KST, 기준 `d401bed`, DB schema062.
[검증](../evidence/runtime-native-access-live-v0368-2026-10-06.json).

## 영향 범위와 실제 결과

기존 세 capability의 original-view/Version 성공은 full native CPU 접근 조건 충족이 아니었다.
기존 native admission mask `0x82401eb`를 완화하지 않고, 사용자 hostPID/Unconfined/세-cap 조합 등
진행 승인 및 격리 pilot 범위와 비교해 같은 system namespace/workstation1의 임시 Pod에서 검사했다.
추가8은 CHOWN/DAC_OVERRIDE/FOWNER/KILL/SETGID/SETUID/SETPCAP/MKNOD다. 파일 소유/접근·신호·
호출 process user/cap·device node를 조작할 수 있는 권한이므로 영향 확대를 명시한다. 이번 실제
효과는 기존 host Python의 calling-process chroot와 original cgroup view 진입/복원·**호출 thread의
effective cap 변경/복원**으로 제한했다. mount/PID/user/net namespace나 다른 host process는 변경하지 않았다.
hostPID·Pod-only AppArmor Unconfined·RuntimeDefault seccomp·drop ALL 후 명시11cap·token off·
NoNewPrivs 설정·RO rootfs/host root·기존 RW platform-parent만 사용했다. privileged helper의 RW/setns
우회는 없다. 새 host staging/prefix/daemon/source/listener/task/unit/GPU/key/journal 생성0이다.

현재 subject/cluster·namespace UID·두 node UID/boot/Ready·helper UID/image/RO mount·pods/exec/
Pod create/delete 권한을 전후 대조했다. server dry-run 뒤 Pod UID
`8ce285c3-e0a0-4fd0-90e4-2026cc60861f`를 생성하고 cached image350/Ready/restart0를 확인했다.
원래 host Python과 v367 공식 wheel의 exact cgroup-view/installer 두 module을 메모리 실행했다.
기존 node current/scoped-runc/systemd-manager/kernel-peer 네 module도 exact wheel SHA와 같았다.
site-packages·원래 runtime 설치는 변경하지 않았다.

실제 E/P/B `0x82c01eb`(기존 native10+PTRACE)에서 kernel installer capture와 access를 통과했다.
같은 호출 thread의 effective만 `0x2c0000`으로 낮추면 source/FD 생성 전 거절됐다. permitted/bounding/
inheritable은 유지하고 effective를 원래 값으로 복원해 같은 installer 재검사를 통과했다.
original cgroup view·다른 namespace·capability·FD count가 복원되고 held view FD2개가 닫혔다.
이 검사는 sealed ELF/root pin·현재 kernel 접근이지 중앙 admission/native/allocation/fence grant가 아니다.

원래 trial handle terminal exit0 뒤 known UID precondition으로 Pod 한 개만 정리하고 fresh 부재를
확인했다. 원래44artifact/root inode·PID1/runc·v365 pair/config/root/state/log/receipt·빈 stage 보존과
두 node/제품4/OIDC Ready를 대조했다. 정리한 Pod는 재생성할 필요가 없는 임시 접근 검사 Pod이며
host 원문은 삭제하지 않았다. 종료/부재를 GPU 반환/fence로 해석하지 않는다.

## 중앙 상태와 검증 수준

08:07:16 UTC의 current API UID/image350·TLS live/ready200·기존 API 역할 READ ONLY 집계에서
schema062·예약/Credit Released4/Unknown1씩·노출 tenant1·usage/ledger0를 재확인했다. Unknown
user-LWS는 Cancel/ApiAbsent/기한 경과·같은 attempt allocation/release/observation 연결0·중앙
독립 source/registration/session/snapshot/fact0다. 기존 tenant 노출 보호를 유지하며 SQL/timeout/
새 tenant·project로 우회하지 않는다. 없는 과거 출처를 새 source로 소급하지 않는다.

이번 제품/TEST 변경0·새 local pytest/전체 collection/native suite/pair/wheel build 재실행0이다.
v367 동일 소스의 관련429/429·전체9,643 수집만·offline7/31/27/585는 **이전 증거**로 참조한다.
실제 접근/거절/복원·원문 보존·UID 정리는 이번 신규 증거다. 문서 링크/JSON/원문 hash 검토·보호
63/11/45/native61/history를 확인한다. 보존35DB 시작/migrate·credentials 출력/회전·DB DML0이다.
actual image350/nodepayload9b8e9c8/v365 pair 그대로며 full CPU/GPU/LWS 비영 정산 수용은 아니다.

## 다음 필수 개발·시험

기존 native 접근 부족이라는 기술적 실패는 위 명시 scope에서 해소됐다. 다음 P1-O3은 독립 original
source/Owned 복구·현재 중앙 권한과 same 적격 LWS의 실제 v5 ingress/lease/CNI/native/OS/signed
first/full CPU/deadline/단절/전체 manager 복원/철회/경쟁/부하다. 현재 취소 실행을 새 admission으로
재채택하지 않는다. 실제 GPU·같은 LWS 비영 중앙 정산/멀티노드 → 동일 offline P2 공식 사용자
여정 → 실제 P3 복구/RPO/RTO·고정 전체 RC가 남는다. 같은 승인 반복 없음·첫 배포판 미완료다.
