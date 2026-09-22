# v0.118 개발 fixture의 물리 backup/WAL 재생

후속 [v0.119 복구점 고정](pilot-local-wal-recovery-point.md)이 현재 구현이다. 아래의 전체 WAL 재생 경로는
snapshot 이후 변경을 제외하지 못했던 이력이며 현재 CLI 계약으로 사용하지 않는다.

2026-09-22. [현재 상태](status.md) · [검증 자료](../evidence/pilot-local-wal-recovery-2026-09-22.json).
P2-D1/P3-V2의 운영 managed DB backup/WAL 복원을 수용한 문서가 아니다.

## 범위와 실행

`scripts/isolated_wal_recovery_drill.py`는 외부 backup·DSN·archive를 입력받지 않고 현재 사용자 전용 새
`/tmp/gpuwal-*` PostgreSQL cluster를 만든다. schema057 migration/seed 뒤 실제 `pg_basebackup -F p -X stream`을
수행하고, **base backup이 끝난 다음** `control.external_identities`에 고유 marker를 commit한다. 기존
`database_snapshot`으로 read-only schema/table/sequence·원장/Credit/balance 상태를 고정한 뒤 WAL segment를
switch/archive한다. 원본 DB를 정지한 후 base backup으로 만든 새 private Unix-socket 후보에서
`recovery.signal`/`restore_command`로 archived WAL을 재생한다. 기존 `verify_restored_database`가 snapshot과
동일 상태를 확인하고 marker가 실제로 있어야만 새 0600 receipt를 쓴다. 모든 DB는 정상·예외 경로에서 상태 확인 후
정지되고 임시 디렉터리는 제거된다. 포착 가능한 SIGTERM은 stack unwind로 정리한다.

별도 시험은 동일 base backup만 실행한 후보에서 post-backup marker가 없고 snapshot verifier가 거부함을
확인한다. WAL 재생 후보는 통과하고 정지/재기동 후에도 같은 상태다. 기존 중앙 snapshot·원장·Credit 검증을
재사용한다. 새 회계기·SQL migration·Unknown 해제 경로는 없다.

CLI 사용은 0700 부모 디렉터리에 **존재하지 않는** 출력 파일을 지정한다.

```bash
.venv/bin/python scripts/isolated_wal_recovery_drill.py --output /tmp/OWNER_PRIVATE_DIR/local-wal.json
```

`local_elapsed_seconds`는 로컬 개발 fixture 시간이지 RTO가 아니다. receipt는 독립 서명된 운영 출처가 아니고,
임시 DB 삭제 후 재감사할 수 없다. archive copy는 같은 host의 `/tmp`이며 off-host 보관이 아니다. DB는 seed
fixture이고 실제 사용자 workload/Unknown/외부 artifact를 재생하지 않는다. 따라서 provider backup 출처,
동일 recovery point의 운영 snapshot, 실제 RPO/RTO, 외부 archive/journal/key 의미, current authority·두 단계 승인,
host credential·systemd/journald·worker 복구, process/dispatch 허용, GPU 물리 반환/fence는 미검증이다.
receipt의 모든 운영 허용 boolean은 false다. 이 도구를 공급자 backup에 사용하지 않는다.

## 읽기 전용 환경 대조와 다음 gate

명시된 test-cluster kubeconfig를 사용한 이번 읽기 전용 조회에서 역사적 cluster UID
`6ed4093c-ef08-4bab-947c-d60283ac91d1` 및 node UID 세 개가 일치했고 세 node는 Ready였다.
`workstation2`는 cordoned 상태이며 `workstation1`에는 과거 ext4 I/O 오류가 미해결이다. 확인한 node cache에는
PostgreSQL image가 없고 cluster에는 PostgreSQL operator/CRD가 없다. `longhorn` StorageClass는 Delete
reclaim policy다. 새 image pull·operator 설치·PVC/노드 변경을 이번 검증의 암묵적 부작용으로 만들지 않았다.
namespace/StatefulSet 생성 권한 여부는 읽기 전용으로 확인했지만, 이는 managed DB 제공자나 승인된 pilot host
config/account spec을 뜻하지 않는다. 클러스터 변경 0, managed DB 접촉 0이다.

다음 구현/검증 gate는 대상·영향·승인 범위가 식별된 격리 pilot에서 provider backup/WAL과 off-host custody,
동일 복구점 dump/snapshot 및 실제 RPO/RTO, 외부 artifact 의미와 host process recovery를 독립 수용하는 것이다.
이 로컬 receipt로 정상 process를 재시작하거나 Unknown·Credit/slot을 해제하지 않는다.
