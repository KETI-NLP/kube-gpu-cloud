# v0.829 후속 — 복원 관측 DB와 외부 원문의 읽기 전용 대조

2026-10-23. 기준 `1eb32cd` / schema064. [외부 staging 계약](restore-external-artifacts.md)의
byte-copy 검사와 [로컬 역할 복원](local-database-role-restore.md)을 대체하지 않는 P3-V2 보완이다.
[검증 기록](../evidence/restore-observation-archive-audit-2026-10-23.json).

## 필요한 변경과 기존 경로 재사용

DB snapshot 일치만으로 외부 archive 파일의 존재·서명·등록/receipt 결속을 검증할 수 없다.
기존 `ObservationArchive.material`은 Hot bytes가 있으면 외부 저장소를 읽지 않는다. 따라서 이 함수를
복구 검사에 쓰면 Hot bytes 뒤에 외부 사본 누락이 가려진다. 또한 기존 filesystem adapter의 정상 생성자는
빈 root/store-id를 생성하므로 읽기 전용 복구 검사에서 그대로 호출하면 안 된다.

`LocalObservationArchive(..., read_only=True)`를 추가했다. 이 모드는 root/marker를 만들거나 수리하지 않고,
기존 owner-private root/identity를 읽어서 대조한다. `get`의 기존 digest·크기·no-follow·파일 권한 검사는
유지하고 `put`은 쓰기 전에 거절한다. 기본값 false의 기존 운영 저장 동작은 그대로다.

공식 deployment CLI에 `verify-restored-observation-archive`를 추가했다. 별도 회계기나 서명 검증기를 만들지 않는다.

```bash
gpu-platform-deploy verify-restored-observation-archive \
  --database-credential /PRIVATE/candidate.dsn \
  --snapshot /PRIVATE/database-snapshot.json --snapshot-sha256 REVIEWED_SHA256 \
  --archive-root /PRIVATE/restored-archive --store-id REVIEWED_STORE_UUID \
  --max-objects 10000
```

명시된 credential은 기존 private-file/DSN 검사로 읽고, 동일한 bounded REPEATABLE READ READ ONLY transaction에서
기존 `_read`의 table/sequence·원장/Credit/위험 snapshot을 대조한다. 각 archive descriptor는 **`stored`**로 읽어
기존 중앙 adapter의 서명·불변 registration·batch hash·receipt 결속 검증을 호출한다. Hot bytes가 남은 경우에도
외부 파일을 생략하지 않으며 Hot material과의 동등성도 대조한다. DB의 source·revocation·Gap/Unknown은 바꾸지 않는다.
최종 snapshot input과 store-id도 다시 읽는다. archive root나 원문·credential 값은 CLI 결과에 출력하지 않는다.

검사는 최대100,000 descriptor, 기본10,000으로 제한한다. pending intent는 복구/재전송하거나 verification 행을
만들지 않고 별도 수로 보고한다. 빈 DB/store와 pending-only는 `populated_archive_bytes_verified=false`,
`all_committed_archive_bytes_verified=false`다. 모든 committed descriptor를 읽었어도 무참조 stray file 전수 검사,
filesystem writer 동결·ABA 부재·분산 공동 snapshot·최신 authority 검증을 뜻하지 않는다.

이 결과는 서명된 과거 archive와 복원 DB의 내용 결속 검사다. 현재 source 허가·private signing key 사용 가능성,
키/epoch·철회·미결 명령의 공동 복구, GPU allocation/fence/반환이나 정상 process 활성화 권한이 아니다.
activation/issuance/dispatch/Unknown-release/현재 source authority/공동 복구/support flag는 모두 false다.

## 실제 사본 조사와 로컬 시험을 분리

이미 승인·보존된 실제064 capture의 manifest와 snapshot, 과거062의 최종 source/restored metadata·receipt·dump hash를
읽었다. 두 사본 모두 observation archive/verification/tombstone/batch/registration/session 여섯 table은0행이다.
과거062는 완료 기록의 state SHA `7d5dfe7d9dcedd29df6cf4ccc6c021188933a187d2c8f7e06b0645e70af4fe32`인
동일 source/restored metadata를 사용했다. 처음 본 별도 초기 snapshot을 완료 사본으로 재표기하지 않았다.
0행은 원래 host/source journal·key의 부재 증거도 아니며, 외부 원문 복구 성공으로 세지 않는다.
이번 live cluster 조회·새 실제 DB capture/복원·host/권한 변경은0이다.

별도 LOCAL 시험은 합성 서명 원문이 있는 새 `/tmp` DB를 custom dump/restore한 뒤, 원본과 inode가 다른 archive
복사본을 읽는다. Hot·RawPurged의 두 양성, 동일 DB/원문에서 동시3 읽기·새 CLI process 재검증·DB/파일 불변을
확인했다. source revoked/Gap은 이력 그대로 남고 새 실행·회계 권한으로 승격하지 않았다.

신규25는 새 TEST18과 store 확장7이다. 외부 파일 누락/변조·identity/snapshot/DB drift·object 제한, 최종 marker/
snapshot 변경·Hot 불일치·pending/empty의 비양성, read-only 생성/수리/쓰기 금지·입력 거절을 포함한다.
최종 관련7파일 **164수집/164 call/164통과**(신규25/기존139),492phase·JUnit385.234초·실패/오류/skip0·경고2·
원래 pytest/driver exit0·source4007 전후 동일·새 `/tmp/garct.4pvbZxq2` pidfile0다. 후보37은 합산하지 않는다.
전체 프로젝트 수집0/실행0이며 RC 전수 회귀는 남는다. 초기 mypy의 nullable row/descriptor 지적은 명시 거절로 보정했다.
Ruff/check-format5파일·mypy생산3파일·설계268요구/원본11hash/7405링크·OpenAPI `--check`·diff의
여섯 정적 검사는 모두 exit0다. 기존 검증 경계나 시험 제외를 완화하지 않았다.

private 감사 `/tmp/gp-archive-audit.uBGZuqjf/audit-result.json`은29 raw/외부6참조,
SHA `caa5f701e51ac3947dca1f98789ee8992804198f5f256eee258a620f76d65e42`다.
직전31·이전426/외부14 원문을 hash 대조했다. SQL001..064·uv.lock·원본11·동결 자료·서명 원문·보존35DB는 유지한다.

## 배포 구분과 다음 개발·시험

생산 source3/TEST2 변경이며 SQL/package metadata/lock/wheel/image 변경은0이다. **현재 실제 image85c34049에는
이번 읽기 전용 모드와 새 CLI가 들어 있지 않다.** 개발 source의 `python -m ...deployment` 시험을 설치물 수용으로
재표기하지 않는다. 최종 공급 반영과 실제 여정에서 새 CLI를 검증해야 한다.

다음 P3는 DB-only 사본과 별개인 원래 source journal/archive·signing-key reference·최신 epoch/철회/미결 명령의
실제 보존본과 DB 계보를 대조하고, 승인된 민감 목적지에서 독립 복구·현재 권한/회계를 검증하는 것이다. 없는 원문을
새 서명으로 만들지 않는다. P1 원래 적격 물리 복구 또는 구체 공유 위험 분리→실제 source-S1/raw/headACK/current·
독립 allocation/end/fence/FD-VMA·같은 LWS/GPU 비영 중앙 정산/다중노드와 P2 live 전체 여정은 여전히 필요하다.
지원 범위·동시/in-flight 장애·운영 자격/custody/RPO-RTO·최종 전수/runbook/RC도 남는다. **첫 배포판 미완료**다.
