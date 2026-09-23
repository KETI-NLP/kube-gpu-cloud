# v0.179 S1 pilot lifecycle receipt와 P1-O3 안전 경계

2026-09-23 KST, 기반 `10c6405`, schema057.
[v0.178 한 전이 rollback CLI](nri-s1-pilot-rollback-step-cli.md)의 admission/install/
rollback chain과 기존 source outbox 원문·ACK를 하나의 로컬 불변 snapshot으로 묶었다.
이는 실제 pilot 실행 뒤 증거를 넘기는 형식이지 allocation/fence·물리 GPU 반환·중앙
정산 권한이 아니다.

## 결합되는 증거

`gpu-platform-nri-s1-pilot-lifecycle --status`는 credential, Kubernetes, CRI, 중앙 API에
접촉하지 않고 다음을 다시 검증한다.

- exact registration/target/manifest/subject에 묶인 admission receipt SHA
- 8개 CREATE 응답과 install journal event head
- 연속된 8개 UID-precondition rollback journal의 각 event head와 cleanup evidence
- 동일 source/epoch/revision/scope의 owner-private retained registration과 single attempt
- 닫힌 SQLite outbox의 schema/FK/integrity, signed raw batch hash chain, 세션별 durable
  head, contiguous ACK prefix/head, Gap receipt 수, quarantine 및 database SHA

중간 rollback journal이 없거나 완료되지 않았으면 status도 실패한다. status는 파일을
생성하거나 변경하지 않는다. `--write-receipt`는 직전에 검토한 `snapshot_digest`를
CAS하고 owner-private final path를 `O_EXCL`로 한 번만 만들고 file/parent를 fsync한다.
동시 writer와 재시작은 기존 receipt를 덮어쓰지 않는다. 검사 사이 outbox bytes나
journal head가 달라지면 CAS가 실패한다. `--verify-receipt`는 재시작 뒤 owner/mode/
크기·canonical digest를 다시 검사하고 현재 local snapshot과 exact match해야 통과한다.

## 회계·현재성 경계

로컬 registration 일치는 검증하지만 중앙 source 등록의 현재성은 네트워크 없이
증명하지 않는다. 빈 outbox, 미ACK 세션, Gap receipt, quarantine은 각각 reason code로
남긴다. live NRI source의 `runtime_events` 외에 필요한 allocation authority,
launch fence, independent deadline, physical release, accounting publish capability도
누락 사유로 보존한다.

receipt는 항상 `accounting_eligible=false`, `release_verified=false`,
`cleanup_complete=false`, `host_gpu_release_verified=false`다. `usage_projection`,
`release_projection`, `central_metering_handoff`는 null이며 Unknown 예약·Credit·호출
slot을 해제하지 않는다. 이후 실제 group/allocation 신원과 독립 증거를 중앙에 연결할
때도 기존 serving observation bridge와 serving metering의 원자 usage/release·원장·
Credit 경로만 사용해야 한다. node-wide pilot receipt를 임의 user group에 직접 연결하는
새 회계기는 만들지 않았다.

집중/관련 회귀는 S1·outbox 31파일 **461/461 통과**(경고2), 그중 lifecycle/outbox/
cleanup/rollback 집중 묶음 **84/84 통과**(경고2)다. 전체 **4,625건은 수집만** 했고
전체 실행 성공으로 보고하지 않는다. Unix socket fixture 때문에 기본 sandbox 첫 실행
3건은 환경 `EPERM`이었으며 허용된 로컬 환경 재실행에서 통과했다. 실제 cluster/host/
managed DB/GPU/중앙 회계 접촉과 변경은 0이다.

다음은 조건을 만족하는 격리 target에서 admission→8 CREATE→실제 NRI raw/head/ACK/
lookup-before-retry→16 rollback을 실행해 이 receipt를 만들고, 별도 allocation/fence/
deadline/physical release/current source 증거와 exact user LWS group을 기존 중앙 bridge와
metering에 수용하는 것이다. S1 `NotReadyForApproval`, P1-O3/V1/V2·P2·P3 미수용이다.
