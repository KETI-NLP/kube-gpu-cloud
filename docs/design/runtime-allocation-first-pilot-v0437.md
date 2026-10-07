# v0.437 실제 source 등록·FIRST 연결 수용

기준 `363ecdbfb3d02444c48aa929c81433cfa3a135b1`/schema062.
[검증](../evidence/runtime-allocation-first-pilot-v0437-2026-10-08.json)을 따른다.
실제 제품 image435·AMD node capsule436의 기존 구현을 사용했다. 이번 저장소 변경은 검증/인계 문서다.
새 제품 구현·이미지 재설치·DB schema/의존성 변경·중복 회계기는 없다. 첫 배포판은 미완료다.

## 실제 대상·영향과 계약

같은 승인 cluster와 두 node UID/boot/Ready·Rancher 주체·제품 API UID/image·host parent/pin을 다시 확인했다.
hostPID/Unconfined/SYS_CHROOT·SYS_PTRACE·SYS_ADMIN/RO host root/RW exact `/var/lib/gpu-platform` 조합의
비 privileged 임시 Pod 하나만 사용했다. hostNetwork/SA token/GPU 요청·NET_ADMIN/NET_RAW·노드 설정 변경은 없다.
Pod UID label CAS와 그 Pod에만 적용되는 API egress 정책 하나를 만들었다.
현재 제품 service/pod 주소의 TCP8443만 허용하고 원래 Host/SNI/CA를 유지했다. Rancher token은 stage에 복사하지 않았다.

만료된 기존 pilot 운영자 자격은 기존 공식 OIDC 회전 도구의 prepare/dry-run/apply/verify로 갱신했다.
같은 issuer Secret UID/RV CAS의 공개 JWKS와 issuer Pod만 갱신했고 TLS key/cert·Deployment spec을 보존했다.
서명 개인키는 메모리 밖으로 내보내지 않았다. 운영자/user token은 개발 호스트의 private `/tmp` 자료이며,
실제 운영자 token의 임시 복사본은 Pod emptyDir에만 두었다. 새로운 tenant/project/권한은 만들지 않았다.

실제 `NvidiaInventory.device_minors()`를 기존 RO helper에서 전후 조회했다.
`GPU-4a80eb89-965d-e9f7-ec0f-a7727d94f789`/minor0는 장치 metadata이며 allocation·NVML process 부재·배타 권위 증거가 아니다.
등록의 cluster/node/boot/device와 capsule build/manifest binding 역시 **행정적 설치 metadata**다.
native 할당·fence·반환·과거 Unknown/Gap의 신뢰를 부여하지 않는다.

## 공식 공급·중앙 등록·재시작

실제 설치된 `runtime_allocation_material --prepare/--register` 및
`runtime_allocation_source_install --initialize`를 변경 없이 실행했다.
원래 중앙 admin/project 재검사·CAS0·고정 멱등 요청·원자 감사/불변 등록을 재사용했다.
동일 저장 요청을 별도 CLI process에서 다시 등록해 같은 receipt와 현재 source 인증/빈 catalog를 확인했다.
실제 wire 응답 유실 주입은 하지 않았다. 로컬 실패/응답 유실 시험과 실제 동일 POST 재전송을 구분한다.

source `01fa5edd-813f-44d4-945d-8d93169cf07b`, epoch `53115b2d-f553-46d1-8162-eeb88b7d2947`,
FIRST session metadata `991eddcd-72a5-4aed-9267-8aa7f9eb382f`다.
등록 digest `1fa852db7e11fd7d4cedbfbc6aba9448466eafc0bf0a5eaf0aaa960ee5ab7d88`, revision1이다.
내구 material/source 디렉터리는 `/var/lib/gpu-platform`의 source/epoch 고정 direct child이며
각각 inode2230485/1875768·owner0·0700, 파일0600이다. 공개 CA도 digest 고정 파일로 보존했다.
Ed25519 key·source token은 이 material에만 남겼고 원문을 출력/반출/커밋하지 않았다.

existing-only loader를 새 process에서 열어 같은 pin/파일/등록·빈 catalog·retained0/ACK0을 대조했다.
동일 FIRST 재초기화는 기존 CLI exit1로, 동일 material 재prepare는 exit2로 거절됐다.
등록되지 않은 source token은 실제 TLS API에서 401이다. session lookup 부재는 metadata 사실이지 물리 반환 증거가 아니다.
중앙 source1/등록 이력1/관리 멱등 기록1/감사1, 중앙 allocation session0이다.
`accounting_eligible`, `release_verified`, `execution_enabled`는 모두 false다.
signed snapshot/head·custody·실제 실행 owner를 만들거나 metadata로 채택하지 않았다.

## 시험·보존과 한계

관련 4파일의 **119 수집/실행/통과**, JUnit108.213초·실패/오류/skip0다.
OIDC 회전·material/relay·FIRST의 실패/경쟁/부분 쓰기/응답 유실/현재 권한/revoke/재시작 시험이며 DB는 새 `/tmp` PostgreSQL이다.
현재 고정 source1,321파일은 직전과 같다. 새 offline prefix 시험은 이번에 실행하지 않았다.
직전 v436의 source/새 prefix 각각207 통과는 독립된 이력이다. 이번119와 합산하지 않는다.
전체460파일 **11,784는 수집만**·전체 회귀 실행/통과0이다. 공식 all-child offline 사용자 여정은 미수용이다.
Ruff/format1,157/mypy561·OpenAPI/문서 링크·SQL/lock63·원본11·동결45/native62/history·직전 private140을 대조했다.

임시 Pod/정책을 known UID 조건부 삭제하고 독립 RO 조회로 부재를 확인했다.
emptyDir 운영자 자격/config 복사본이 없어졌음을 확인했다. 삭제는 복구/secure erasure를 보장하지 않는다.
내구 material/key/token/source.json/SQLite/공개 CA·네 원래 S1/log/prefix·capsule433/436·mount4635/pin/부분 root는 보존했다.
새 S1/daemon/unit·GPU 실행·API/worker/DB/RBAC rollout·수작업 SQL writes/migrate·보존35DB 접촉0이다.
같은 gp_api native TLS/password RO의 등록 후/정리 후 집계가 동일하다.
Unknown 예약/hold1씩·eligible group0·usage/ledger0다. 직전 v436과의 공통 집계 대조는 **회차 간** 비교이며
이번 등록 직전의 원자 행 snapshot이 아니다. DB 전체 행 불변을 주장하지 않는다.

예비 adapter 오류도 보존했다: auth_mode의 예상값 보정(`oidc-access-token`), installer 내부 inventory 조회 실패,
FIRST 거절 exit 예상값1 보정이다. 기존 RO helper inventory를 사용했으며 helper로 키 생성/host 쓰기/native 집행을 하지 않았다.
inventory 실패의 NVML/cgroup 인과는 확정하지 않았다. guard·제품 코드는 완화하지 않았다.

## 다음 필수 티켓

**P1-O3 actual signed first/restore custody → 적격 사용자 LWS 연결**이다.
이미 생성된 source/key/원문/고정 pin을 그대로 사용한다. 다시 prepare/FIRST/신원 생성/키 회전으로 기존 원문을 대체하지 않는다.
현재 original native/RPC/중앙과 원래 owner/서명을 대조해 최초 실행·응답 유실·worker 재시작·drain을 검증한다.
과거 Unknown/Gap의 원래 신원/권위 이력은 독립 조사/집행 대상이다. SQL/timeout/새 tenant/project 우회는 없다.
이어 actual GPU/whole-owner 소실/독립 fence/전체 반환/기존 중앙 적격 비영 정산·지원 멀티노드·진척/ETA
→ same P2 분리 DB/offline API·CLI·worker 여정 → P3 복구·운영·RC/최종 전체 회귀다.
동일 승인 재질문·권한 확대·선택 기능 추가로 종료 조건을 미루지 않는다.
