# v0.176 S1 pilot admission receipt와 설치 journal handoff

2026-09-23 KST, 기반 `97ffb62`, schema057.
[v0.175 admission-only CLI](nri-s1-pilot-admission-cli.md)의 성공을 stdout에만
두지 않고, 실제 CREATE 경계가 소비할 수 있는 owner-private 내구 receipt로
연결했다. 이 receipt는 설치 승인, allocation/fence 권한, host/GPU 상태 또는
중앙 회계 증거가 아니다.

CLI는 기존 입력에 UUID `attempt-id`와 새 `receipt-file`을 요구한다. 모든 사설
입력·target·manifest 검토 후 API transport를 만들기 전에 receipt의 직접 상위가
현재 사용자 소유 0700 directory이고 전체 chain이 symlink 없이 traversable하며
최종 이름이 존재하지 않는지 확인한다. 상위 directory FD는 `O_NOFOLLOW`로 고정해
그 FD 기준으로 존재 확인·생성·읽기·fsync한다.
성공한 8개 개별 strict dry-run 보고서는 다음 값에 묶여 canonical JSON으로 한 번만
0600/O_EXCL 생성되고 file과 parent directory를 fsync한다.

- registration 전체 digest와 v2 target digest
- manifest digest와 고정된 8객체 순서별 request digest
- expected Kubernetes subject
- cluster/node/boot와 사전 준비된 두 namespace UID
- admission 보고서 digest와 UUID attempt
- `actual_create_issued=false`, `install_authorized=false`,
  `allocation_or_fence_authority=false`

재실행은 기존 final receipt가 있으면 transport 접촉 전에 중단한다. 동시 writer는
O_EXCL로 하나만 성공하며, 부분 write 오류는 파일을 임의 덮어쓰거나 성공으로
승격하지 않는다. reader는 final component no-follow, owner/mode/link/size, strict
JSON, canonical bytes, report digest와 현재 registration/target/manifest/subject를
모두 다시 검사한다.

`prepare_install_journal`만 검증된 receipt의 SHA-256과 subject를 기존
`S1InstallJournal` 불변 scope에 넣고 runtime verification marker를 설정한다.
공개 `create_next_pilot_object`는 이 marker·receipt digest·subject binding이
없으면 API 조회나 CREATE intent 전에 거부한다. 기존 `_create_next_pilot_object`는
합성 하위 포트 시험용이며 live CLI wiring이 없다. 재시작은 receipt를 다시 읽어
같은 journal scope만 열 수 있고 receipt digest 변경은 `S1InstallScopeChanged`로
실패한다.

집중 2파일 **21/21**, S1 전체 관련 28파일(HTTPS transport 포함)
**365/365 통과**(경고2)했다. 첫 sandbox 실행의 30실패는 AF_UNIX/로컬 TLS socket
생성 EPERM이었으며 허용된 로컬 socket 환경에서 같은 364건을 재실행해 모두
통과했다. 상위 directory FD 음성 시험 추가 후 최종 365건도 같은 환경에서 모두
통과했다. 전체 **4,589건은 수집만** 했다. 실제 Kubernetes admission/CREATE,
host, GPU workload, managed DB, 보존 DB, 중앙 회계 변경은 모두 0이다.

현재 H200에는 owner-private v2 target·전용 두 namespace·비공유 Node·완전한
좁은 권한과 pullable image digest/host rollback 범위가 없으므로 이 CLI를 live로
실행하지 않았다. 다음은 정확한 격리 범위에서 새 receipt CLI를 실행하고, 그
receipt로만 한 번의 실제 8객체 create/UID rollback canary를 시작하는 것이다.
그 뒤 독립 source 원문·head/ACK/replay를 기존 중앙 observation→usage/release·
원장·Credit 경로에서 수용한다. S1 `NotReadyForApproval`, P1-O3/V1/V2·P2·P3는
미수용이다.
