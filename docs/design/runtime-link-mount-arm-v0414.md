# v0.414 실제 ARM PID1 birth0 호환과 첫 전송 실패 보존

2026-10-07 KST, 기준 `e7228344a32440997c47461c9d1917bd2614023d`/schema062.
[검증](../evidence/runtime-link-mount-arm-v0414-2026-10-07.json), [현재 상태](status.md),
[필수 티켓](../handoff/sol-development/04-remaining-work.md), [기존 mount](runtime-link-mount-v0412.md).

## 최소 신원 계약 정정

승인된 실제 Spark ARM64 PID1 start_ticks는 0이다. 기존 ShimIdentity는 root PID1/parent0에 이미
이를 허용하지만 새 mount plan은 모든 숫자를 양수로 제한했다. mount의 PID1 birth만 uint64 범위
0..2**64-1로 맞췄다. bool/음수/overflow는 거절하고 두 namespace inode는 계속 양수여야 한다.
PID1 held pidfd·현재 boot/birth/ELF·user/mount namespace·원래 parent/inode와 느린 IO 뒤 검사를
유지한다. 0을 누락/default로 간주하지 않으며 실제 0→1 교체는 효과 전에 거절한다.
profile/원문 shape·기존 positive birth receipt·exclusive 출력/무채택/무재시도 계약은 유지한다.
새 key/journal/schema/회계기·allocation/fence/물리 반환/정산 권위는 없다.

## 실제 승인 대상과 첫 실행

같은 system namespace UID와 Spark node UID/boot/Ready·기존 helper UID·ARM64·host Python/원래 PID1 ELF,
승인 권한과 출력 부재를 다시 확인했다. cached toolkit image v1.19.1/원래 imageID를 Never로 사용했다.
hostPID/Unconfined/CHROOT·PTRACE·ADMIN/RO host root/RW exact platform-parent·seccomp RuntimeDefault를
server dry-run과 실제 Pod에서 대조했다. privileged/hostNetwork/SA token·GPU 요청은 false/0이다.
새 ConfigMap1/Pod1을 생성했고 DirectoryOrCreate로 Spark의 `/var/lib/gpu-platform` root0755
device66306/inode11010780이 만들어졌다. 기존 runtime/CNI/RBAC/Secret/DB/GPU는 변경하지 않았다.

첫 검사기는 API가 RW의 false readOnly 필드를 생략한 데 KeyError로 종료했다. 원본 script/오류를
보존하고 기본 false 의미만 반영했다. 같은 Known Pod UID `217d89ef-def3-42de-a785-ef864bbb0206`의
readback만 보완했으며 CREATE를 재실행하거나 다른 객체를 채택하지 않았다.
PID1 birth0과 원래 parent의 plan을 캡처한 뒤 최초 mount 요청 한 번을 보냈다.
긴 base64 module을 exec `-c` 인자에 담아 Rancher nginx가 `414 Request-URI Too Large`를 반환했다.
mount receipt는 없으며 요청/실패/Unknown을 보존했다. 같은 출력 install은 재시도하지 않았다.

임시 Pod/ConfigMap만 원래 UID precondition으로 정리했고 새 parent와 모든 intent/원문을 보존했다.
후속 API read7/RO exec2에서 두 helper/boot·workstation 원래 mount4635/private170930924·Spark
새 parent를 확인했다. Spark mount 경로는 관찰되지 않았지만 이를 Known no-effect/반환으로 바꾸지 않는다.
system Pod0·두 runtime-custody 부재는 그 시점의 관측이며 source/current authority가 아니다.

## 고정 검증과 다음 필수 단계

source1,286·관련10파일 source307/307·80.166초, 새 설치본 동일307/307·80.164초다.
신규6·mount 전체50이 양쪽 통과했고 사례 일치·원래4 Popen씩 terminal/exit/JUnit·실패/오류/skip0이다.
fresh offline7/31/27entrypoint/625payload·새 /tmp PG 공식 API/CLI/worker 재시작6/dump restore가 통과했다.
주 interpreter 제품 module366는 새 prefix이며 TEST peer repo imports는 남고 all-child wheel-only는 아니다.
전체437파일11,006은 수집만·전체 회귀 묶음 실행/통과0이다. 과거·소스·설치 수는 합산하지 않는다.
Ruff/format1,117·비증분 mypy549·보호63/11/45/native62/history·이전 private93 SHA 대조가 통과했다.

다음은 긴 exec URI를 피하는 짧은 명령/STDIN 전송과 **별도 새 exclusive mount 출력**의 계약·실패/경쟁/
재시작·새 설치본·actual Spark 설치다. 기존 Unknown 출력을 재실행·채택·제거하지 않는다.
이어 공식 등록/admission/S1/source·최신 실제 runtime/capsule/원래 private pin builder,
owner 소실/GPU 집행/전체 반환/적격 기존 중앙 비영 정산/멀티노드 → 같은 actual P2 공식 여정 →
P3 배포/장애/복구/RPO/RTO·고정 RC·최종 전체 회귀다. same approved host 조합은 재요청하지 않는다.
과거 실패·외부 GPU FD·Unknown 예약/Credit/slot·보존35DB는 유지하며 첫 팀 배포판은 미완료다.
