# v0.110 외부 restore artifact staging·receipt 계약

2026-09-21. [v0.109 독립 restore 실행 관측](restore-execution-observation.md) 뒤의 비활성 P3-V2 로컬 단계다.
[검증 기록](../evidence/restore-external-artifacts-2026-09-21.json), [현재 상태](status.md),
[남은 티켓](../handoff/sol-development/04-remaining-work.md)을 함께 본다.

## 목적과 경계

v0.104 backup manifest가 pin한 외부 artifact 여섯 종은 지금까지 원본 존재·hash만 검증했고, 별도 restore staging
복사본과 연결되지 않았다. v0.110은 v0.109까지의 DB restore/disposition/observer chain을 전부 다시 검증한 뒤,
각 외부 artifact의 owner-private 별도 복사본을 backup bytes와 exact 대조해 불변 receipt로 만든다.

이 결과의 `external_artifact_staging_bytes_verified=true`는 파일 bytes가 staging 영역에 별도 존재한다는 뜻뿐이다.
invocation/revocation journal 재생, archive 의미, signing key 사용 가능성이나 current runtime 적용을 검증하지 않으므로
`external_artifact_restore_independently_observed=false`, `external_evidence_semantics_validated=false`다. 모든
process/credential/dispatch/Unknown-release gate는 닫혀 있다.

## exact staging catalog

`gpu-platform-external-artifact-restore-catalog/v1`은 backup/deployment/restoration UUID, aware staging 시각과 다음
여섯 item의 절대 경로·SHA-256·byte 수를 canonical JSON으로 고정한다.

1. immutable object completion manifest
2. unresolved invocation request journal
3. observation raw archive manifest
4. policy/runtime/template revision 집합
5. revocation/tombstone journal
6. signing key reference·복원 절차 artifact

catalog와 staging file·directory는 owner-private이어야 한다. file은 regular, no-follow, single-link이고 최대256MiB다.
각 copy의 hash와 byte 수는 backup artifact와 exact해야 한다. 원 backup 경로/inode 또는 다른 staging item의 inode를
재사용할 수 없다. 즉 원본을 복원본이라고 다시 가리키거나 hardlink 하나를 여러 item으로 제시하지 못한다.

signing-key item은 v0.104가 정의한 **reference artifact**의 exact copy일 뿐 private-key bytes의 복원·활성화 증거가
아니다. catalog timestamp와 restoration ID도 수행자 주장이고 독립 observer 서명이 아니므로 운영 의미를 부여하지 않는다.

## current head/epoch binding과 replay 금지

receipt는 current-state의 여덟 generation/digest를 다시 고정한다. artifact별 연결은 다음과 같다.

| artifact | current anchor binding |
| --- | --- |
| immutable objects | bytes pin만 적용; 별도 current head 없음 |
| invocation request journal | invocation request head |
| observation archive | observation source head |
| policy/runtime revisions | dispatch epoch, runtime inventory head, serving backend epoch |
| revocation/tombstone journal | revocation/tombstone head |
| signing key references | access·cluster credential epoch |

v0.109 verifier가 v0.108 live DB disposition, current authority와 raw observer chain까지 재계산하고 v0.104 verifier가
current evidence file을 다시 hash한다. receipt 생성 뒤 source, current evidence, observation bundle, catalog 또는 staging
bytes가 바뀌면 fail closed한다. 더 최신 current state를 backup journal로 되돌리거나 journal을 replay하지 않는다.

모든 item은 `StagedArchive`, `replay_allowed=false`, `activation_allowed=false`다. 특히 unresolved invocation을 다시
전송하거나 revocation을 생략하고 과거 credential을 살리는 명령은 없다. Unknown reservation·Credit hold·execution은
기존 상태로 남고 이 receipt가 물리 GPU 반환이나 정산 완료를 주장하지 않는다.

## bundle·재시작·다음 단계

`restore-external-artifact-bundle`은 normalized catalog, receipt와 여섯 staging input pin을 owner-private O_EXCL/fsync
bundle에 기록한다. 같은 catalog 재전송은 새 output directory에서 같은 bundle SHA를 만들고 동시 writer 중 하나만
성공한다. verifier는 v0.104~109 원본, live DB, current authorities, observer raw, catalog와 staging files를 다시 읽는다.
`restore-external-artifact-process-gate`는 모든 검증 성공 뒤에도 항상 실패한다.

로컬 시험은 새 `/tmp` PostgreSQL과 합성 외부 bytes만 사용한다. 실제 v0.93 backup, 운영 archive/journal/key store,
독립 외부 restore observer, current cluster, host/systemd에는 접촉하지 않는다. 다음 P3-V2 단계는 승인된 격리 환경에서
실제 외부 복원을 독립 관측하고 current cluster owner UID/epoch/allocation 및 두 단계 운영 승인과 결합하는 것이다.
