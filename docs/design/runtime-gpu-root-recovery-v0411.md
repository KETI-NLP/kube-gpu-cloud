# v0.411 — 부모 Known 뒤 원래 root의 정리 전용 복구

기준 `8fcb8365cc0f1422e809d8c5cf61ff7ed5a1babd`/schema062.
[검증](../evidence/runtime-gpu-root-recovery-v0411-2026-10-07.json).

## 수정 대상과 계약

v410은 같은 세션에서 부모가 없어져도 root를 해제하지만, 전체 owner context가 닫힌 뒤 일반 Owned 복구는
부모를 다시 열어야 했다. 복구에 신규 실행 조건을 재적용하는 이 결함을 정리 전용 경로로 분리한다.
일반 Owned/native/생성 경로의 부모 조건은 그대로다. 새 allocation/current provider·store/key/회계기는 없다.

`restore_root_detach`는 기존 S1의 Known parent `done`, closed original inventory, 원래 signed bootstrap·journals,
부모 결과가 고정한 전체 member heads, 현재 모든 중앙 Owned mask, 원래 boot/PID1/actor/namespace와
Known pin의 exact directory/inode/link/program을 요구한다. 원래 Program/Ready가 완전한 history를 대상으로 한다.
이미 root intent가 있으면 결과 Known/Unknown 모두 새 native 복구를 시작하지 않는다. Known은 역사 metadata만 조회한다.
parent 결과의 `done`은 해당 job의 기록이지 GPU 반환 증거가 아니다.

## 구현과 효과 경계

기존 graph·bootstrap·동일 member flock/authority lease·중앙 권한 composition을 재사용한다.
trusted 내부 cleanup mode는 graph policy에 고정되며 원래 PIN_PROFILE만 받는다. 사라진 parent를 열거나 inspect하지 않는다.
root metadata 복구 중에는 pin의 OBJ_GET을 지연한다. 전체 member가 같은 signed custody로 구성되고 현재 중앙 mask가
대조된 뒤, borrower→root lease 순서에서 원래 inode만 재연다. 느린 OBJ_GET 전후 전체 raw/권한/actor를 다시 확인한다.
변경된 head/boot/namespace/inode/port를 새 정상값으로 채택하지 않는다. 실패 후보 FD는 닫되 pin·원문을 삭제하지 않는다.

정리 전용 reader는 모든 runtime 호출의 CurrentRuntime 양성을 거부한다. state/create/start/kill/device-allow 등
native·deadline·allocation 경로를 재허용하지 않는다. graph dispatch도 거부하며 중앙 mask 자체는 native 권위가 아니다.
복구 context는 기존 `OriginalGPURootDetach`만 제공한다. 동일 S1 Intent→원래 exact-link 효과→Result/CAS를 사용한다.
root 효과 뒤에는 attached readback으로 현재성을 주장하지 않는다. 원래 root identity·raw·pin·현재 중앙 mask를 검증한다.
Unknown 효과/결과는 새 controller가 재실행하거나 absence/404/close로 Known 승격하지 않는다.
결과 bool CAS·멱등성·불변 이력·기존 usage/release·원장/Credit·Unknown 예약/slot을 유지한다.
link detach 기록은 physical release/fence/allocation/settlement 증거가 아니다.

부모 제어와 복구는 `current_control_members`를 공유한다. 느린 PID1/HTTP IO 이후 마지막 전체 head/actor 검사를 유지한다.
이미 종료된 원래 creator/shim의 재생성·source 연결·새 key를 요구하거나 만들지 않는다.

## 시험 수준

고정 source1,282·관련26파일 source977/977·618.216초, 새 설치본 동일977/977·636.249초다.
실패/오류/skip0·신규11 양쪽 통과·사례 일치·source 전후 동일이다. 원래 네 Popen씩 terminal/exit/JUnit을 보존했다.
source/offline/wheel은 비중복이다. fresh offline7제품/31의존성/27entrypoint/623payload·새 /tmp PG 공식 여정,
worker 재시작6/dump restore 통과다. 주 pytest/product-service interpreter 제품 module385는 새 prefix다.
TEST peer repo imports는 남으며 all-child wheel-only를 주장하지 않는다.
전체435파일10,938은 수집만·전체 회귀 묶음 실행/통과0이다. 예비·이전 소스 통과를 합산하지 않는다.
Ruff/format1,113·비증분 mypy547·보호63/11/45/native62/history·현재 private90/이전 private120 SHA 대조 통과다.
새 시험은 전체 기존 graph context/FD 종료 후 부모 경로 접근 거부 상태의 재구성, 경쟁 exact-once detach,
runtime 양성 거부, 기존 intent/native/result Unknown 비재실행, all-member 철회 전/후 OBJ_GET,
Known metadata-only 재조회, original signed head/inode/actor boot 및 cleanup mode 교체 거절을 다룬다.
signed 원문·SQLite·nofollow·local harmless ELF/process는 실제 로컬이다. PID1/root UID/BPF/bpffs는 명시적 TEST projection이다.
전체 호스트 프로세스 crash/실제 bpffs 보존·GPU 반환/정산을 이 로컬 context 복구 시험으로 입증했다고 하지 않는다.
예비 첫 실행은 7통과/1실패 뒤 중단됐다. TEST가 존재하지 않는 record_id를 import한 것이며 제품 권한 실패가 아니다.
보정 예비 1건은 빈 borrower journal의 last record를 기대해 실패했다. 실제 유효한 signed kill intent를 추가해
fixed member head가 달라지는 거절 시험으로 수정했고 단독 1건 통과했다. 예비 도중 편집된 소스를 최종 고정 결과로 합산하지 않는다.
예비 실행 및 과거 v410/v409/v400/v397/v396 실패·미확정 부채를 보존한다. 이전 통과는 최신 소스 통과가 아니다.

2026-10-07T11:09:06Z 실제 API read2/RO exec2에서 원래 두 helper UID와 두 host boot/namespace/cgroup2/bpffs/승인 parent를 대조했다.
workstation1 runtime-pilot은 기존 root0700/inode1863060이고 spark parent/runtime-pilot과 두 link-pins는 아직 없다.
host/cluster/mount/pin/BPF/GPU mutation0·Secret/managed/보존35DB 접촉0이다. 실제 GPU FD census/반환 권위로 해석하지 않는다.

## 남은 조건과 다음 순서

Known pin 뒤 Program/Ready가 없는 **더 이른 설치 실패 단계**의 전체 제어는 여전히 별도다.
부모 Known proof가 고정한 signed Program/Ready 기록을 제거·보충하거나 누락 raw를 소급 증명하지 않는다.
원래 v409 pin 제어 포트를 해당 실패 단계의 기존 creator/parent 종료와 연결해야 한다.

승인된 platform-parent의 host-lifetime 전용 bpffs mount/private0700 child provisioning·운영 builder 명시,
실제 owner 소실/지원 kernel/GPU FD 경계 시험은 남아 있다. shared `/sys/fs/bpf`는 변경하지 않고 다른 FD 소유자를
종료/이동/whitelist하지 않는다. 동일 승인 조합은 반복 승인 없이 현재 대상·UID·boot·권한·영향을 대조해 진행한다.

이어 actual P1 GPU 집행/전체 반환/적격 기존 중앙 비영 정산·다중 노드 → 같은 actual P2 공식 offline 여정 →
P3 배포/장애/복구/RPO/RTO·고정 RC·최종 전체 회귀다. 첫 배포판은 미완료다.
