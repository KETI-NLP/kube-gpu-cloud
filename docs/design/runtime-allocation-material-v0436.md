# v0.436 내구 source 자격 공급과 중앙 FIRST 등록

기준 `0f42cd25a400783939927c4762f173942c74ccd6`/schema062.
[검증](../evidence/runtime-allocation-material-v0436-2026-10-08.json)을 따른다.
개발 및 AMD node capsule436, actual 제품 image435를 구분한다. 첫 배포판은 미완료다.

## 계약과 구현

v434 FIRST outbox는 이미 등록된 키·source 자격을 요구한다. `runtime_allocation_material`이 그 입력을 공급한다.
새 API/schema/회계기·의존성·uv.lock 변경 없이 기존 중앙 admin/project 재검사·CAS·멱등·감사/불변 등록 이력을 재사용한다.

`--prepare PRIVATE_CONFIG`: profile/parent pin/공개키 제외 revision1 등록 template/project/reason을 받는다.
template를 먼저 검증하고 source/epoch에 고정된 새 direct-child leaf만 atomic mkdir0700 한다.
Ed25519 raw32 키·random64hex source token·canonical 등록·CAS0/고정 idempotency key의 관리 요청을 O_EXCL0600/fsync한다.
파일 해시·parent/leaf pin을 마지막 manifest에 남긴다. 완료/부분 leaf의 재prepare·수리·삭제·키 재생성은 거절한다.
보존 FD와 현재 pathname을 전후 대조한다. symlink/hardlink/모드/파일 변경을 거절하고 공개키·token hash·등록 관계를 재검증한다.

`--show PRIVATE_CONFIG`: 완전한 기존 material만 읽고 네트워크/중앙 현재성을 주장하지 않는다.
`--register PRIVATE_CONFIG`: 같은 material과 별도 운영자 token/TLS 설정을 받는다. 운영자 자격은 material에 복사하지 않는다.
기존 AuthorityRemote origin/CA/Host/SNI·literal 목적지·proxy/redirect 거절을 재사용한다.
관리 header는 source 관리 POST에서만 닫힌 If-Match/Idempotency-Key를 허용한다.
응답 유실/재시작은 **같은 저장된 요청/key**를 중앙 operation replay로 재전송하며 현재 운영자 권한도 다시 검사한다.
별도 로컬 ACK journal/회계기는 없다. 정확한 관리 응답·source 전용 현재 등록/빈 catalog와 material/운영자 파일을 대조한다.
revoke·다른 등록·기존 세션·양성 권위 flag·파일 교체를 성공으로 수용하지 않는다.
기존 `runtime_allocation_source_install --initialize`에 같은 등록/키/token을 연결한다. loader는 create=False를 유지한다.

등록 template의 cluster/node/boot/device/build/authority binding은 운영자가 명시한 metadata다.
실제 공급은 같은 승인 대상의 현재 node·원래 실행/provider binding에 별도로 대조한다. 이 모듈은 native 권위를 부여하지 않는다.
빈 outbox/등록 ACK는 signed first/restore custody나 allocation head가 아니다. 새 material로 과거 owner/Unknown/Gap을 복구하지 않는다.
Unknown/Credit/slot의 SQL·timeout 해제·새 tenant/project 우회와 404/Pod 종료/ACK의 물리 반환 해석은 금지한다.

## 수행한 검증

고정1,321파일·관련8파일·원래4 Popen씩 terminal/JUnit에서 source/새 offline prefix 각각 **207 수집/실행/통과**다.
신규79(material69/relay10)·raw ID207 동일·정규화/skip0·87.868/89.257초다.
16 creator 경쟁·부분 쓰기/fsync 실패·파일/parent 교체·process exit91/재시작·비밀 미출력을 검증했다.
새 /tmp PostgreSQL 실제 API/UoW의 응답 유실 뒤 동일 POST replay·현재 권한/revoke·FIRST 기존 loader 연결을 시험했다.
실제 loopback pinned TLS Host/SNI/redirect 거절도 시험했다. native node/device 권위는 TEST 입력이다.
새 제품7/locked 의존성31 prefix에 TEST dependency/peer bridge를 명시한다. 공식 all-child 사용자 여정은 미수용이다.
전체460파일 **11,784는 수집만**, 전체 실행/통과0이다. 예비72 중4 실패→통합4 중2 실패→교정72/확장86은 별도 보존·합산 제외다.
closed shape 호출/TEST control schema/revoke URL을 교정했으며 중앙 guard를 완화하지 않았다.
Ruff/format1,157/mypy561·OpenAPI/문서 링크·SQL/lock63·원본11·동결45/native62/history·직전 private111을 대조했다.

actual 같은 cluster/두 node UID·boot·Ready/주체/API435·원래 pin을 대조했다.
승인된 hostPID/Unconfined/세 capability/RO root/RW exact `/var/lib/gpu-platform` 조합으로 임시 installer Pod1만 생성했다.
공식 hash-pinned 설치기로 새637payload/제품7/의존성31 capsule을 별도 불변 leaf에 한 번 설치했다.
실제 파일·모듈 hash 및 `-I -B -m ... --help` exit0를 확인했다.
기록된 Pod UID 정리/부재·stage 원문 부재·네 원래 S1/log/prefix·capsule433/새637payload·mount4635/pin/부분 root를 RO 대조했다.
source key/token/등록/outbox·daemon/unit/S1·GPU·API/worker/DB/RBAC/NetworkPolicy 변경0·임시 자격 공급0이다.
same gp_api native TLS/password 읽기 전용 전후 aggregate 동일·Unknown 예약/hold1씩·source0·eligible0·usage/ledger0이다.
전체 행 불변 snapshot은 아니다. 보존35DB 접촉/시작/migrate0·수작업 SQL writes0이다.
actual 설치/CLI 조회는 유효 source 등록·signed custody·사용자 GPU 실행 수용이 아니다.

다음 **P1-O3 actual 원래 node-bound binding/material 등록→FIRST→signed first/restore custody→적격 사용자 LWS**다.
같은 native/RPC/current central의 실행/응답 유실/worker 재시작/drain → actual GPU/whole-owner/fence/전체 반환/기존 중앙 적격 비영 정산·멀티노드
→ same P2 → P3/RC·최종 전체 회귀를 수행한다. 동일 승인 재질문·NET_ADMIN/NET_RAW 확대·선택 기능 추가는 없다.
