# P2/P3 — API-only 접근 projection을 보존하는 runtime 업그레이드 준비

2026-10-23 / 기준 `679aea4` / schema064.
[검증](../evidence/pilot-access-runtime-projection-2026-10-23.json) · [직전 image 반입](pilot-recovery-image.md).

## 실제 결함과 보정

현재 cluster/subject/권한·원래 Deployment4 UID/spec/Ready·공유 Secret release·완료 reader plan을 읽었다.
Secret/자격 원문은 메모리에서만 처리했고 저장/출력하지 않았다.
기존 `prepare_secret`과 worker3의 새 image 준비는 성공했지만 API는 `PilotDeploymentProjectionDrift`였다.
원인은 이미 설치된 API-only 접근 자료의 merge/copy suffix와 전용 mount가 알려진 DB-role materializer에서 빠진 것이다.
이것을 DB 역할 오류나 Kubernetes 권한 부족으로 설명하지 않는다.

`pilot_api_access_inputs`로 기존 `MERGE`/ `access_materializer`를 옮겨 초기 공급과 업그레이드가 같은 함수를 재사용한다.
기존 `run_pilot_access_supply`의 공개 이름은 재노출하며 suffix bytes도 기존 commit과 같다.
새 구문·비밀·키·source·회계기·상태 권위를 만들지 않았다.

기존 `--isolate-runtime-database-role` 경로는 이제 **API의 정확한 기존 접근 projection**을 보존할 수 있다.
최초/세대 Secret 이름의 닫힌 형식,0600 복사 구문·원래 read-only mount,0440 Secret mode,
기존 cluster 파일 집합+adapter fragment/선택 probe2개를 정확히 대조한다.
원래 Secret 이름/items·mount·컨테이너 설정은 유지하고 image/기존 release marker만 기존 준비 경로에서 바뀐다.
실제 Secret UID/내용·현재 권한이나 공급 head의 적격성을 이름 형식에서 추정하지 않는다.

임의 suffix·다른/중복 Secret·누락/추가/path 변조 items·더 넓은 mode·optional·RW mount,
worker/product/sidecar/다른 init의 직접 접근 mount를 거절한다.
새 API variant는 canonical digest 동등성으로 숫자1을 boolean true처럼 채택하지 않는다.
기존 legacy/isolated/서버 기본값 경계·role별 DSN 격리·현재 UID/RV/CAS·기존 이력은 유지한다.

## 실제 입력 재대조와 미실행 경계

동일 클러스터 입력을 보정 후 다시 읽어 **API 포함4개 모두 메모리 준비 성공**을 확인했다.
이전 reader plan SHA `20b36550b751d0d20c626406bf7bbcf468ef5bfcdf76e39638e458aee1728931`/
현재 원래 spec 결속·공유 Secret data digest는 전후 같았다.
이는 실제 현재 입력을 읽은 증거지만 **서버 dry-run·실제 CAS·rollout·DB 역할 심사·GPU/정산 수용은 아니다**.
원래 제품 image85c34049·reader 공급·DB/Unknown 변경0이며 raw source365 반출도0다.

추가 미완료가 있다. 완료 reader 공급 plan은 원래 shared data/spec/image ID에 정확히 결속돼 있다.
image/release를 바꾸면 기존 공급/세대 guard가 drift로 거절해야 하며 이를 완화하거나 부모 history를 편집하면 안 된다.
**새 release 전환을 기존 완료 parent/head/Secret UID·정확한 image/manifest 변경과 불변 이력에 결속하는 경로**를
다음 묶음에서 구현·실패/경쟁/재시작 시험해야 한다. 이 연결 전에는 실제 runtime CAS를 진행하지 않는다.
이번 projection 보정만으로 실제 전환이 안전하다고 선언하지 않는다.

## 시험·보존

신규24는 최초/세대·probe 유무4개 보존/응답 유실 후 desired 재준비,19개 변조·노출 거절,
8동시 호출에서 원본 불변/동일 준비 결과다. 이 동시성은 순수 준비 함수이며 새로운 live CAS 경쟁 수용이 아니다.
기존 초기 공급/세대의 응답 유실·4/8경쟁·실제 child exit73/새 process 재개·현재 권한/UID/CAS도 회귀했다.

최종6파일 **413수집/413 call/413통과**(신규24/기존389),1239phase·JUnit121.783초·
실패/오류/skip0·경고2·원래 pytest/driver exit0·source4017 전후 동일이다.
`/tmp/gp-access-rollout.q1i9df26/final/command.json`·collection/phases/JUnit을 보존한다.
초기 private 시험 driver에 discovery stderr가 섞여 syntax exit1/pytest 수집0인 시도와 보정 전108통과는 합산0이다.
전체 프로젝트 수집/실행0·새 `/tmp/gpar-test.7wOOQiC6` PG pidfile0·보존35DB 접촉0다.

private 감사 `/tmp/gp-access-rollout.q1i9df26/audit-result.json` SHA
`81ed2bd58b59616b7246093e53d09bf9a41a2e36424c877c8aa5f84ad1ab12de`/78자료·직전152/도구161을 보존한다.
scripts3/TEST1 변경이며 packaged payload877은 기존 wheel/image와 같아 새 wheel/image build/import0다.
SQL001..064·uv.lock·원본11/동결45는 보존한다. Ruff/format4·scoped mypy3·설계/원본hash/링크·OpenAPI/diff로 검토한다.

## 다음 개발·시험

우선 완료 reader 공급의 parent/head/Secret UID를 보존하는 **runtime release 전환 결속**과
현재 권한/정확한 CAS·응답 유실 재조정·같은 이력 재개·후속 reader 세대/Ready 검사를 연결한다.
이를 수용한 뒤 같은 제품의 서버 dry-run→공식 전환/기존 Secret 비release·역할/Unknown 보존을 검증한다.
이미 반입한 후보 f542c21e와 실제 제품85c34049는 구별하며 완료 image/CPU를 반복하지 않는다.

source365 두 파일/목적지의 명시 반출 승인→같은 과거235 DB/archive/key reference·epoch/철회 공동 복구,
P1 적격 원래 복구/구체 위험 분리→실제 LWS/GPU 비영 중앙 정산·다중노드/P2 live 여정,
P3 동시/in-flight·운영 공동 복구/custody/RPO-RTO·최종 전수/runbook/RC도 남는다.
새 tenant/source/SQL로 Unknown을 우회하지 않으며 **첫 배포판 미완료**다.
