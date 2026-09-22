# v0.117 disposable PostgreSQL 복원 실행 harness

2026-09-22. [v0.116 격리 인계](pilot-restore-drill-handoff.md)가 후보 DB의 상태 동등성만 대조하고 dump 실행 출처를
관측하지 못하는 로컬 공백을 좁힌다. [검증 기록](../evidence/pilot-local-restore-execution-2026-09-22.json)과
[현재 상태](status.md)를 함께 본다. 이 스크립트는 개발·시험 전용이며 운영 managed DB 복구 명령이 아니다.

`scripts/isolated_restore_drill.py`는 기존 custody/quarantine verifier로 정확한 backup path·SHA와 dump·외부
원문을 먼저 대조한다. dump는 현재 사용자 소유 0600 regular single-link 파일이어야 하고 `/tmp` 아래의 사용자 전용
디렉터리 계보에 있어야 한다. 기존 보존 DB나 운영 저장소 경로를 입력으로 받지 않는다. 출력은 현재 사용자 소유
0700 디렉터리의 새 0600 파일만 허용한다. root 실행은 거부한다.

운영자가 `max-dump-bytes`, `max-temp-bytes`, `timeout-seconds`를 명시해야 한다. 스크립트는 `/tmp`의 사유 공간이
임시 예산 두 배 이상인지 확인하고, 새 private Unix-socket PostgreSQL cluster와 새 `drill` DB를 만든다. 지정
custom dump SHA를 전후 대조하면서 `pg_restore --no-owner --no-privileges`를 직접 실행한다. 0이 아닌 종료,
timeout, 표본 추적 임시 용량 초과는 실패로 기록 없이 종료한다. 성공 시 기존 v0.116 read-only handoff를 호출해
schema057 모든 table/sequence·원장/Credit/balance·Unknown 상태가 source snapshot과 같은지 확인한다. 새
cluster는 정상/실패 모두 정지·삭제되고, 성공 결과만 owner-private 파일에 O_EXCL로 남긴다.

후속 중단 경계 보강: CLI의 주 스레드가 받는 첫 SIGTERM은 예외로 전환하고, 정리 중 두 번째 SIGTERM은
무시한다. `LocalPostgres.start()`가 server 기동 뒤 반환하기 전 중단돼도 해당 새 `/tmp` data directory의
`pg_ctl status`를 확인해 살아 있는 server를 정지한다. 복원 중 중단은 자식 `pg_restore`를 kill/wait한 뒤
server를 정지한다. 주 스레드가 아닌 호출은 거부한다. 이는 포착 가능한 SIGTERM/예외 경계이며 SIGKILL,
호스트 전원 단절, `pg_ctl` 자체 정지 실패까지 자동 정리됐다는 증거는 아니다.

임시 용량은 주기적으로 표본 추적하는 **soft cap**이며 압축 dump의 순간 팽창을 절대적으로 격리하는 cgroup/quota가
아니다. `pg_restore`는 archive SQL을 실행하므로 **자신이 생성한 신뢰 가능한 로컬 fixture dump에만** 사용한다.
경로·소유권 검사만으로 임의 SQL이 안전해지지 않는다. 보존 DB 또는 외부/운영 provider dump를 이 개발 스크립트에
복사해 실행하지 않는다.

결과 `gpu-platform-local-disposable-restore-execution/v1`은 실제 로컬 명령 성공·동일 dump SHA·새 격리 DB의
read-only 상태 대조와 elapsed seconds를 기록한다. ephemeral DB는 종료돼 후속 verifier가 독립적으로 재대조할
수 없고, 로컬 파일은 운영 서명 증거가 아니다. 따라서 `evidence_semantics_validated=false`,
`operational_dump_provenance_validated=false`, 실제 RPO/RTO·off-host custody·외부 archive/journal/key 의미·current
authority·두 단계 승인·process/credential/dispatch·Unknown 해제·GPU 반환/fence 모두 false다. `local_elapsed_seconds`
를 운영 RTO로 쓰지 않는다.

현재 읽기 전용 환경 대조에서 역사적 테스트 클러스터 UID와 세 node UID는 일치했지만, 개발 세션에는 승인된 pilot
host config/account spec·managed PostgreSQL target이 없다. 새 host-level service, 노드/권한, 운영 DB 변경은 이번
범위에 포함하지 않았다. 다음 작업은 대상·영향·승인 범위가 확정된 격리 pilot 환경에서 실제 backup/WAL·복원과
host credential/systemd/journald/worker 수용을 진행하는 것이다.
