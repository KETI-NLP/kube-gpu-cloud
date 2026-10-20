# v0.401 — 원래 GPU current의 운영 CRI 복구 연결

## v0.818 보정 — 원래 native guard 유지·Unknown metadata 복구 순서

[최신 status](status.md) · [현재 검증 기록](../evidence/first-release-regression-2026-10-21.json). 아래 v0.401의 시험 수와 다음 작업은 당시 이력이며 현재 작업을 지시하지 않는다.

현재 marked GPU 복구의 정확한 연결은 `CentralRuntimePermissions → OriginalNativeCurrentReader → 같은 InstalledGPUCurrent`다. CRI 복구가 옛 직접 연결만 요구하던 결함을 보정했다. 중앙 mask는 여전히 한 개이며 native reader의 concrete type·authority의 원래 등록 slot·같은 authority/native·같은 installed reader와 자체 pin을 검사한다. bare callback이나 임의 중첩 reader를 허용해 성공시키지 않는다. 기존 현재 중앙 권한 I/O 전후 policy pin과 같은 held shim·origin/ref/peer/program/GPU binding 대조는 유지한다.

보존된 marked Create의 `process_identity_required`가 참이면 bind의 원래 `state` lease부터 native guard가 필요하다. bootstrap은 이 guard를 bind 전에 설치하고, `InstalledGPUCurrent.bind`는 원래 등록된 guard만 정확히 한 단계 확인해 같은 자기 reader에 연결한다. lease 검사를 생략하거나 Unknown 이력을 무표시 상태로 고치지 않는다. 이 순서로 Unknown metadata/CRI 서비스를 복원해도 Create 재실행·관측 Raw 없는 Start·allocation/fence/물리 반환·정산을 허용하지 않는다. guard 생성은 새 PID/process/source/claim의 발견이나 과거 누락 원문 복원이 아니다.

기존 전용24건의 직접 연결 기대2곳을 정확한 guard chain 검증으로 바꾸고, 서비스 활성화 전·중앙 I/O 중·활성 owner에서 bare/inner reader·authority/native·등록 slot·closed 변조18건을 추가했다. 기존 Unknown 재시작·16 경쟁자·동일 listener/이력·단일 mask·credential 회전·중앙 거절 시험을 유지한다. `/tmp` 후보227건과 실제 저장소 보정 뒤 회귀를 구분하며 최신 실행 수·미완료 조건·원래 실패/중단 기록은 검증 JSON을 따른다. CPU/legacy/Owned-only 경로·SQL/lock·원래 서명/Gap·중앙 회계는 바꾸지 않는다. 실제 GPU/LWS 비영 정산 및 첫 배포판 수용은 여전히 미완료다.

## v0.401 이력

기준 `1d2c8bb617adc468328222d42797d174a1416083`/DB schema062.
[현재 상태](status.md)/[검증](../evidence/runtime-gpu-cri-recovery-v0401-2026-10-07.json).

## 이번 필수 연결 보정

P1-O3의 marked GPU bootstrap을 기존 late CRI 복구에 연결한다. v0.400의
`InstalledGPUCurrent`는 bootstrap에서 원래 중앙 mask를 이미 구성한다. 기존
`runtime_gpu_node.restore`는 그 필수 `permission_remote`를 전달하지 않았고,
`runtime_cri_recovery.restore`는 이미 구성된 mask 위에 두 번째 mask를 만들려 했다.
이는 운영 adapter의 실제 연결 결함이다. 새로운 provider/회계기나 별도 복구 store로
우회하지 않고 같은 signed bootstrap/key/journal/target과 원래 reader를 재사용한다.

`runtime_gpu_node.restore`는 명시적인 `permission_remote` 입력을 기존 bootstrap으로
전달한다. 생략된 입력을 발견하거나 기본 positive reader로 대체하지 않는다.
marked GPU CRI 복구는 같은 입력을 전달하고 bootstrap이 만든 정확한
`CentralRuntimePermissions` 한 개를 사용한다. authority/native target/original reader/
remote/peer/program이 정확히 원래 구성인지 검사한다. legacy unmarked GPU는 기존
명시적 중앙 wrapper를 한 번만 구성하며 새 설치 profile로 승격하지 않는다.

## 서명 origin과 초기 권한 I/O

bootstrap은 느린 manager/bind 작업 뒤 **완성된** `gpu_binding`을 원래 signed
`gpu_permissions`와 다시 대조한다. 방금 변경된 origin/kind로 계산한 binding이
자기 자신과 일치하는 것만으로 원래 설치 권한을 대신하지 못한다.
credential-free origin/kind/reference/peer/program만 보존한다. 같은 origin의 운영
credential 회전은 허용하지만 새로운 origin/kind/peer를 원래 이력으로 채택하지 않는다.

CRI 활성화는 현재 중앙 Owned 권한을 조회하기 **전** 원래 composition을 pin한다.
조회 후 같은 authority/current reader와 remote/native reader/target/peer/program/ref/
GPU binding digest·pin을 재검사하고, 같은 held original shim을 다시 확인한다.
I/O 도중 바뀐 reader/peer/remote를 새 정상 정책으로 기억하지 않는다. 생성된 owner도
같은 pin을 보존하므로 활성화 뒤 target/peer/binding과 pin의 동시 변조를 거절한다.
현재 권한/CAS/멱등성/원래 불변 이력·중앙 usage/release/원장/Credit/원자 회계·감사는 유지한다.

## 자원·Unknown·복구 한계

같은 retained listener의 duplicate와 기존 authorizer의 own pidfd만 서비스가 소유한다.
이미 수락한 호출은 원래 run handle로 drain하고 timeout에 취소/재실행하지 않는다.
실패·경쟁·재시작·close는 원래 listener/held shim/원문/claim을 지우지 않는다.
중앙 mask 재사용은 allocation/fence/물리 반환/정산 권한을 추가하지 않는다.
기존 concrete GPU reader의 allocation은 항상 false이며 실제 기존 issuer가 별도로 검사한다.

이는 **같은 original runtime/creator lease가 살아 있는 metadata/CRI 서비스 복원**이다.
새 cleanup actor로 전체 original owner 소실 후 parent/root/app/native graph를 복구하는
구현이 아니다. marked GPU의 `recovery_only`/callback/OS override fallback은 계속 거절한다.
Unresolved Create는 재시작 뒤에도 새로 실행되지 않는다. API404/Pod 종료/관측 누락/
ACK/합성 fixture나 absent GPU FD를 물리 반환·정산 증거로 해석하지 않는다.
Unknown 예약/Credit/slot을 timeout이나 SQL로 해제하지 않는다.

## 검증 수준과 다음 필수 작업

전용 24건은 실제 signed OCI/bootstrap/journal·central nonce wire·retained Unix listener를
사용한다. root/controller/shim/OS/kernel 양성·rootful peer authentication은 **TEST**다.
기존 CRI 복구 시험은 실제 로컬 pidfd/IPC를 유지하며 초기 권한 I/O 변동 3건을 추가했다.
single mask/같은 origin credential 회전/서명 origin race/활성화 I/O 철회/활성 owner 변조/
Unknown/16 경쟁자/두 metadata 재시작/borrowed 자원 보존을 검증한다.
이는 실제 rootful CRI/GPU 실행·전체 owner 복구·반환·정산 수용이 아니다.
최종 관련/설치본/전체 수집·실행 수는 연결된 검증 JSON과 최신 status를 따른다.
고정 source1,254·관련14파일 source560/560·294.184초, 새 설치본 서비스560/560·296.173초다.
추가27건 양쪽 통과·실패/오류/skip0·각 원래 네 Popen 모두 terminal·소스 전후 및 사례 집합 동일이다.
366 제품 module의 새 wheel prefix는 네 pytest/service 주 interpreter에서 확인했다. 기존 TEST peer
일부는 repo transport를 직접 import하므로 모든 child까지 완전 wheel-only라고 주장하지 않는다.
전체420파일10,575는 수집만이다. fresh offline7/31/27/612payload·새 /tmp PG 재시작6/dump restore,
Ruff/format1,085·비증분 mypy536·보호63/11/45/native62/history 통과다.
첫 고정 source559통과/1실패·294.179초는 별도 보존한다. TEST 변조 CID가 SHA-256이 아니었고
원래 거절 조건 유지·유효한 다른 CID·실제 변조 확인으로 시험만 보정했다. 예비19/19도 합산하지 않는다.

2026-10-07 03:59:03 UTC의 read-only pilot 대조에서 원래 cluster/namespace/node UID와
두 node boot가 일치했고 두 노드 Ready·GPU allocatable 각1·system Pod 생성 권한을 확인했다.
system namespace의 기존 PSA는 privileged다. 이는 현재 권한·자원 **조회**이며 새로운
host 조합의 server dry-run/실행, 실제 kernel/driver-FD 현재성·GPU 수용을 대신하지 않는다.
최초 private 조회의 입력 directory/node alias 오류는 보정했고 원래 실패 report를 보존한다.
실제 host/mount/RBAC/NET/BPF/GPU/managed DB/Unknown 변경은0·보존35DB 접촉0이다.
이미 승인된 동일 host 조합은 재요청하지 않으며 실제 효과 직전 최신 대상/권한/영향을 대조한다.

다음은 **전체 original owner 소실 후 Owned parent/root/app/native graph 복구** 및 trusted
운영 member builder의 concrete 입력 전체 적용이다. 원래 signed invocation/프로그램 ID·시간/
owner·cgroup inode·PID birth/boot를 복구 전후 검증하고 새 creator 채택/이름 matching을 금지한다.
creator 소실/PID·inode 재사용/현재 권한 철회/다중 cleanup 경쟁/복구 중 재시작·설치본을 시험한다.
이어 actual P1 GPU 집행/철회/race/restart/전체 반환·적격 중앙 비영 정산/지원 멀티노드 →
동일 actual P2 공식 offline API/CLI/worker 여정 → P3 복구/RPO/RTO/고정 RC·최종 전체 회귀다.
v400 source 재시작·v397 publication·v396 종료의 원래 미확정 실패는 새 부분 통과로 덮지 않는다.
SQL001..062/uv.lock·원본11·동결45·native62·역사 원문을 보존한다. 첫 배포판은 미완료다.
