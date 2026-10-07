# v0.405 — 최초 GPU 효과 전 전체 original 참조 보존

기준 `fa9c976a5800be1c1c9d625282306a0e2ad90100`/DB schema062.
[현재 상태](status.md)/[잔여 작업](../handoff/sol-development/04-remaining-work.md)/
[검증](../evidence/runtime-gpu-host-references-v0405-2026-10-07.json).

## 기존 저장소에서 보존하는 계약

기존 process-local `gpu_claims`는 owner 소실 후 전체 member 목록이 아니다.
현재 디렉터리 목록·이름·BPF tag로 원래 member/root를 발견하거나 새 creator를 채택하지 않는다.
운영 최초 CRI authorizer가 이미 확보한 **원래 bootstrap receipt SHA**를 `prepare_native`에 전달한다.
trusted runtime의 `configure_gpu`도 같은 참조 보존을 거쳐야 root 효과를 수행할 수 있다.
호출자가 receipt를 누락하면 파일의 현재 hash를 원래 권위로 재포착하지 않고 거절한다.

같은 기존 S1 `events`에 `HostGPUReference`를 효과 전에 append한다. 새 DB/table/key/store는 없다.
원래 host plan/attempt/manifest·cluster/node/boot와 서명 bootstrap의 directory/inode/owner/mode,
원래 receipt SHA·runtime journal binding·공개 키·deadline plan SHA를 보존한다. 비밀 키는 기록하지 않는다.
첫 member만 root 설치 참조이며 뒤 member는 같은 root와 ordered 목록에 보존된다.
target/디렉터리/inode를 다른 bootstrap·키·custody로 바꾸지 않는다. 동일 참조 replay는 metadata 멱등성이다.

원래 signed bootstrap을 기존 `load`로 검증하고 node/custody/plan/key/held writer lock과 대조한다.
최초 효과 전 native root의 원래 inode와 binary hash도 확인한다. `load`는 복구용 핀 재구성이며
그 자체로 native filesystem 현재성을 검사하지 않는다는 점을 별도로 처리했다.
원래 creator/runtime lock 아래 capture→S1 commit→현재성→capture를 대조한다.
root/deadline/기존 issuer·중앙 usage/release·원장/Credit·원자 회계/감사는 기존 경로 그대로다.

## worker·CAS·실패·재시작

원래 S1 connection은 다른 thread에 넘기지 않는다. worker는 pin된 기존 파일의 `mode=rw` connection만
열고 `synchronous=EXTRA`/`BEGIN IMMEDIATE`를 사용한다. constructor/schema init/create/migrate는 하지 않는다.
원래 process/view/header/file inode pin을 연결 전후·append/commit 전에 검사하고 자신의 connection만 닫는다.
동일 참조 경쟁은 단일 event가 되고 conflict는 rollback된다. commit 전 실패와 commit 응답 유실은 다르다.
응답 유실 뒤 남은 참조는 지우지 않는다. metadata 멱등 조회가 GPU Unknown 재실행을 허용하지 않는다.

`HostGPUReferencesClosed`는 정확한 현재 inventory digest의 CAS로 목록과 신규 admission을 닫는다.
register/close 경쟁에서 새 member를 빠뜨린 채 오래된 digest로 닫을 수 없다. 재시작 뒤도 다시 열지 않는다.
기존 host admission gate는 closed 이력을 현재 읽어 신규 집행을 거절한다.
이 cutoff는 프로그램 detach·기존 GPU FD/context/DMA 중지·creator fence·물리 반환 receipt가 아니다.
Unknown 예약/Credit/slot과 root/parent 프로그램·원문·키·SQLite는 그대로 보존한다.

`verify_inventory`는 보존된 exact 목록만 읽어 각 원래 signed bootstrap/key/target/custody/plan/inode를
재검증하고 slow I/O 뒤 전체 S1 head를 대조한다. 원문 누락·교체·동시 변경은 거절하며 누락 member를 생략하지 않는다.
S1 hash chain은 별도 서명 권위가 아니다. 이 목록·legacy bootstrap만으로 Owned 권한을 부여하거나
root 프로그램을 발견/attach/detach하거나 GPU 양성을 만들지 않는다. 각 cleanup의 현재 중앙 Owned 검사는 별도 필수다.

## 증거 수준과 남은 필수 구현

고정 source1,264·관련35파일 source1,292 수집/실행/통과·624.213초,
새 설치본 동일1,292 수집/실행/통과·622.210초·실패/오류/skip0·사례 집합 정확히 일치다.
신규 참조28/host closed admission1건 양쪽 통과·원래 네 Popen씩 모두 terminal·소스 전후 동일이다.
379 제품 module은 주 pytest/product-service interpreter의 새 prefix다. 일부 TEST peer repo import는 남는다.
전체424파일10,698은 수집만·전체 회귀 묶음 실행/통과0이다. 예비/소스/설치 수를 합산하지 않는다.
fresh offline7/31/27/616payload·새 /tmp PG 공식 API/CLI/worker 재시작6/dump restore,
Ruff/format1,095/mypy540·보호63/11/45/native62/history·private70/이전 private79 SHA를 대조했다.
예비22통과/1실패에서 native root 현재성 누락을 발견해 최초 효과 전 root inode/binary 검사를 보정했다.
원래 JUnit과 이후 예비27통과를 보존하며 최종 고정 소스 통과에 합산하지 않는다.
v400 creator/source 재시작·v397 publication·v396 종료의 미확정 실패도 새 부분 통과로 덮지 않는다.

실제 로컬 private S1 SQLite/hash chain·서명 bootstrap/key·harmless ELF/OCI/central wire를 시험한다.
host/root/PID1/BPF 양성은 명시적 TEST다. 실제 클러스터 변경·GPU 권위/물리 반환/정산 수용은 아니다.
같은 승인 hostPID/AppArmor Unconfined/SYS_CHROOT·SYS_PTRACE·SYS_ADMIN/RO host root/RW platform-parent
조합을 다시 묻지 않는다. 실제 효과 직전에는 최신 환경/권한/영향을 대조한다. 보존35DB는 접촉하지 않는다.

이번 구현은 **P1-O3 전체 공유 graph 복구의 내구 inventory 선행 부분**이다. 공유 root를 빌린 member의
독립 Owned 복구·원래 root journal 프로그램 ID/time/owner/tag·parent/unit invocation·cgroup inode·
PID birth/boot를 대조한 전체 앱 정리와 parent/root 종료·중간 재시작은 아직 미완료다.
이미 원래 GPU 효과가 발생했지만 이 목록이 없는 과거 이력을 새 목록으로 소급 수용하지 않는다.
creator 소실·철회·PID/inode 재사용·cleanup 경쟁·원문/응답 손실을 같은 기존 중앙/journal에 연결하는 것이 다음이다.
이어 actual P1 GPU 집행/전체 반환/적격 기존 중앙 비영 정산/멀티노드 → 동일 actual P2 offline 공식 여정 →
P3 복구/RPO/RTO/고정 RC·최종 전체 회귀다. 선택 기능 없이 첫 배포판 종료 조건을 유지한다.
