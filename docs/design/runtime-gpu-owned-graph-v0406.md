# v0.406 — 보존된 전체 original GPU member의 Owned 복구

기준 `52f4b7e5c15e1c983d44c930c3b355239d2f775f`/DB schema062.
[현재 상태](status.md)/[잔여 작업](../handoff/sol-development/04-remaining-work.md)/
[검증](../evidence/runtime-gpu-owned-graph-v0406-2026-10-07.json).

## 계약과 구현

`restore_owned_graph`는 같은 기존 S1의 닫힌 exact inventory만 받는다. 전체 original signed
bootstrap receipt·공개 키·target/custody/plan·directory inode를 검증하고 원래 첫 root member부터
기존 `restore_owned`로 journal flock을 전부 획득한다. 일부 member가 누락되거나 다른 owner가
lock을 보유하면 부분 graph를 제공하지 않는다. 새로 연 후보 핸들만 닫고 원문·S1·기존 owner는 보존한다.
원래 전체 target와 정확히 같은 permission remote map이 필수이며 디렉터리 발견·tag matching은 없다.

각 member의 원래 signed creator는 S1의 SELF placement 이후 Known creator와 같고, manager는
원래 S1 PID1이며 cluster/node/boot가 같아야 한다. 원래 root journal의 프로그램과 parent를
S1 creator/daemon/PID1·parent group/inode와 대조한다. actor는 독립 승인 root 정리 process이지
새 creator/shim이 아니다. 이전 creator/shim의 생존이나 신규 source/allocation을 요구하지 않는다.

공유 root를 빌린 member는 자기 journal에 root 설치 이력이 없어야 한다. 닫힌 exact graph가
원래 root member의 **기존 journal lease 아래** 이력을 읽기 참조로 제공한다. 원래 Ready receipt가
필수이며 Unknown Ready를 새로 완료하지 않는다. root 이력을 borrower journal에 복제하지 않는다.
원래 프로그램 ID/load time/owner/tag·protected NVIDIA majors·cgroup namespace/root/parent inode와
actor/PID1 birth/boot를 기존 kernel/private-manager 경로로 현재 검사한다. slow I/O 뒤 같은 원문,
전체 S1 head·graph/member/root object pin을 재검사한다. 같은 이름/ID/tag의 교체 객체는 채택하지 않는다.

중앙 권한은 각 member의 기존 `CentralRuntimePermissions`가 원래 peer/reference로 Owned AND한다.
`dispatch_all`은 기존 닫힌 Owned operation만 받으며 전체 실행 전, 각 member 실행 전후에 모든 member의
현재 중앙 Owned 권한을 다시 검사한다. 철회는 첫 효과 전 또는 다음 member 전에 멈추며 앞서 완료된
원래 Receipt/Unknown을 보존한다. native/device/deadline effects·멱등 replay는 각 원래 installer/journal이
담당한다. graph는 별도 회계기/store/key/table/schema를 만들지 않고 중앙 usage/release·원장/Credit을 바꾸지 않는다.

graph-wide lock을 잡은 채 member locks를 중첩하지 않는다. root 읽기는 borrower→원래 root lease
순서이고 root는 borrower lease를 잡지 않는다. 같은 graph의 경쟁은 기존 per-member lease로 직렬화한다.
actor 재시작은 원래 signed histories를 열어 기존 멱등 조회만 한다. 응답 유실의 Unknown 재실행은 없다.
close는 자신의 member contexts만 닫으며 빌린 S1·원문·키·SQLite·BPF·parent는 남긴다.

## 한계와 다음 필수 단계

이것은 전체 original member를 복구해 기존 Owned **단계 하나를 실행하는 로컬 구현**이다.
parent stop/root detach·creator 전체 fence·GPU FD/context/DMA 종료·물리 반환·정산 수용은 아니다.
결과의 parent/root/physical-release/settlement 비트는 false다. 앱 종료나 닫힌 목록으로 이를 추정하지 않는다.
원래 app allow·anchor invocation이 없는 member의 device-deny/unit stop을 보충하거나 허용하지 않는다.
목록 없는 과거 원문에 inventory를 소급 생성하지 않는다. API404·Pod 종료·관측 누락을 반환으로 쓰지 않는다.

다음 P1-O3는 원래 전체 app 정리 이력을 요구하는 parent/root 정리와 중간 재시작·현재 권한 재검사다.
이어서 actual P1 GPU 집행/전체 반환/적격 기존 중앙 비영 정산/멀티노드 → 같은 actual P2 offline 공식
API/CLI/worker 여정 → P3 복구/RPO/RTO/고정 RC·최종 전체 회귀다. 첫 배포판은 미완료다.
같은 승인 hostPID/AppArmor Unconfined/SYS_CHROOT·SYS_PTRACE·SYS_ADMIN/RO host root/RW platform-parent
조합은 재요청하지 않는다. 실제 효과 직전 최신 대상·권한·영향을 대조하며 외부 GPU FD 소유자를 임의 종료하지 않는다.
보존35DB를 접촉하지 않고 DB 시험은 새 /tmp PostgreSQL만 사용한다.

## 검증 수준

실제 로컬 S1 SQLite·두 개의 서명된 원래 member journal·harmless ELF·중앙 nonce wire를 시험한다.
host/PID1/cgroup/BPF 양성은 명시적 TEST이며 실제 GPU 권위·반환·정산 증거가 아니다.
고정 source1,266·관련36파일 source1,321 수집/실행/통과·808.244초·실패/오류/skip0·원래 네 Popen terminal이다.
fresh offline7제품/31의존성/27entrypoint/617payload·새 /tmp PG API/CLI/worker 재시작6/dump restore가 통과했다.
새 설치본 동일36파일1,321 수집/실행/통과·804.229초·실패/오류/skip0·원래 네 Popen terminal이다.
신규 graph29건 양쪽 통과·사례 집합 정확히 일치·소스 전후 동일·source/offline/wheel 비중복이다.
380 제품 module은 주 interpreter의 새 prefix다. 기존 TEST peer repo import는 남고 all-child wheel-only는 아니다.
전체425파일10,727은 수집만·전체 회귀 묶음 실행/통과0이다. 예비/소스/설치 수를 합산하지 않는다.
Ruff/format1,097/비증분 mypy541·보호63/11/45/native62/history 통과·보존35DB 접촉0이다.
예비 TEST original admission/major/CID 오류와 원문 누락의 OS 경로 오류 정규화를 원래 JUnit으로 보존한다.
제품 권한 조건은 완화하지 않았다. v400 source 재시작·v397 publication·v396 종료의 미확정 실패도 보존한다.
2026-10-07T06:53:14Z RO3회에서 승인된 namespace/node UID·두 boot/Ready/GPU각1·system Pod 생성 권한을 대조했다.
이번 actual cluster/host/권한/GPU/managed DB/Unknown 변경·Secret 조회0이다. 마지막 actual image350/nativepair365는 새 배포가 아니다.
private78·이전 v405 private70 SHA를 대조했다. agent wheel SHA256 `dfa05614e45669d1f8450879f0f23ce2f735bf980bc8c12b58e4b4a26dfbced4`,
설치 module SHA256 `91b4524e4a5703904dcdfe6d992bf0f2191bea779f75bae7df2a42f5e60b4659`다.
기존 의존성/TEST fork deprecation 경고도 원래 로그에 남겼다. 실제 GPU 집행/정산·첫 배포판 완료가 아니다.
