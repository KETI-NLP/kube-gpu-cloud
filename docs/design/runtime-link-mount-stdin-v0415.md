# v0.415 짧은 stdin bootstrap과 실제 Spark 전용 host mount

2026-10-07 KST, 기준 `7a7a2e1a33fd314af45ea6b323e57f0ebf48c7d8`/schema062.
[검증](../evidence/runtime-link-mount-stdin-v0415-2026-10-07.json), [현재 상태](status.md),
[필수 티켓](../handoff/sol-development/04-remaining-work.md), [이전 실패](runtime-link-mount-arm-v0414.md).

## 원래 출력 보존과 짧은 전송

v1 profile/원문 shape/고정 `runtime-link-pins-v0412` receipt 검증은 그대로다.
v2는 승인 parent의 별도 고정 `runtime-link-pins-v0415/original`만 사용한다. 임의 host 경로를 받지 않는다.
profile/leaf/point를 원래 plan에 묶고 current IO마다 대조한다. 새 출력도 exclusive mkdir/원래 held FD mount이며
기존/부분 출력은 채택·제거·재시도하지 않는다. v414 HTTP414/Unknown 경로를 새 Known으로 바꾸지 않는다.
이 출력은 설치 환경일 뿐 GPU allocation/fence/물리 반환/정산의 재시도나 새 권위가 아니다.

`stdin_transport`는 순수 pinned 전송 자료를 만든다. 짧은 fixed 코드·module SHA·operation·input SHA만 argv에
두고 source/input은 stdin envelope에 넣는다. source64KiB/input16KiB/envelope128KiB 상한, 정확한 두 키와
중복 JSON·base64·SHA·operation을 **module 실행 전에** 검증한다. receiver는 `-O`에서도 검사를 생략하지 않는다.
host에는 source를 복사하지 않으며 development imports/new key/journal/schema/회계기·console entrypoint도 없다.
기존 standalone module CLI에 같은 원문/stdin/SHA를 공급한다. 이 helper는 remote executor나 tenant 선택 권한이 아니다.
PID1 birth0/held pidfd·boot/ELF/user+mount namespace·현재 capability/원래 parent·느린 IO 뒤 전체 경로 검사는 유지한다.

## 실제 ARM 수용

현재 Spark node/boot/system namespace·원래 helper UID/image/host Python·원래 parent inode11010780을 대조했다.
새 출력 부재와 생성/exec/삭제 권한을 확인하고 같은 승인 조합의 server dry-run을 수행했다.
known installer UID `edc3117c-4958-4252-913d-b4018365c8e2`, cached toolkit v1.19.1/원래 imageID/Never,
hostPID·Unconfined·SYS_CHROOT/SYS_PTRACE/SYS_ADMIN·RO host root/RW exact parent·seccomp RuntimeDefault를 검증했다.
privileged/hostNetwork/SA token/GPU 요청은 false/0이다. 원래 parent를 Directory로 사용하며 다시 만들지 않았다.

실제 exec URI는1,500bytes·stdin23,316bytes였다. 같은 고정 source/새 wheel 모듈 SHA
`0b1fca1db6866a043835d0bba5d6af78872977df490aba308a1cc1874e6065de`를 실행했다.
최초 install/check 모두 exit0이고 같은 v2 receipt를 반환했다. host mount-ID3484/bpf device83/root inode1/
sticky0700·private inode163292026/root0700이다. 새 host dir2/bpffs1 외 GPU program/link/pin/runtime/CNI/RBAC/Secret/DB 변경0이다.
임시 Pod/ConfigMap2개만 original UID precondition으로 정리했다. host 출력/원문/PVC·이전 Unknown은 보존했다.
후속 original helper RO exec2로 같은 boot/host namespace/mount ID/root/private inode와 FS magic을 대조했다.
workstation v1 mount4635/private170930924와 첫 부분 inode1868683·Spark 원래 parent도 그대로였다.
system Pod0·runtime-custody 부재는 시점 관측이며 반환/현재 실행 권위가 아니다.

이는 실제 installer 소실 뒤 **kernel host-lifetime mount** 수용이다. host reboot/전원 손실·runtime 전체 owner crash,
실제 BPF program/link/GPU 집행·fence·전체 반환/중앙 정산·다중 노드 사용자 실행 수용은 아니다.
Pod 종료/404/원문 서명/ACK·mount receipt만으로 그러한 수용을 선언하지 않는다.

## 고정 시험과 다음 티켓

source1,286·관련10파일 source325/325·80.171초, 새 설치본 동일325/325·80.192초다.
신규18·mount/transport 전체68 양쪽 통과·사례 일치·원래4 Popen씩 terminal/exit/JUnit·실패/오류/skip0이다.
예비68 통과는 최종 고정 묶음에 합산하지 않는다. receiver 검사 강화/-O 시험을 최종 고정 전에 적용했다.
fresh offline7/31/27entrypoint/625payload·새 /tmp PG 공식 API/CLI/worker 재시작6/dump restore 통과다.
주 interpreter 제품 module366는 새 prefix이며 TEST peer repo imports는 남고 all-child wheel-only는 아니다.
전체437파일11,024는 수집만·전체 회귀 묶음 실행/통과0이다. 이전 소스·소스/설치 수는 합산하지 않는다.
Ruff/format1,117·비증분 mypy549·보호63/11/45/native62/history·이전 private93 SHA 대조를 통과했다.

다음 필수 P1-O3는 공식 등록/admission/S1/source credential·최신 실제 runtime/capsule 설치와 이번 원래 private
directory pin의 builder 선언이다. same original owner 소실·GPU 집행/전체 반환/적격 기존 중앙 비영 정산·지원
멀티노드를 실제로 수용한다. actual 제품 image350/기존 host capsule9b8e9c8/native pair365는 이번 wheel과 다르다.
이어 같은 actual P2 공식 offline 사용자 여정 → P3 배포/장애/복구/RPO/RTO·고정 RC·최종 전체 회귀다.
fixture S1/KubeKnown/source grant를 실제 권위로 쓰지 않고 외부 FD·Unknown 예약/Credit/slot·보존35DB를 유지한다.
같은 승인 조합은 재요청하지 않는다. 선택 기능 추가 없이 첫 팀 배포판은 미완료다.
