# P2/P3 — 완료 reader 이력에 결속한 실제 runtime 전환

2026-10-23 / 기준 `56d4306` / v0.829 / schema064.
[검증](../evidence/pilot-access-runtime-transition-2026-10-23.json) · [현재 상태](status.md).

## 완료 범위와 경계

기존 완료 reader 공급의 parent plan/head/immutable Secret UID를 보존하면서
이미 반입된 복구 image로 같은 pilot의 제품4개를 전환했다.
strict 서버 dry-run5 → 원래 UID/RV CAS5 → 새 Pod/ReplicaSet/이미지 ID·Ready4 →
동일 head 읽기 전용 재검증을 실제 수용했다. 초기 apply와 첫 verify는 NotReady였고,
그 결과를 보존한 채 같은 이력의 verify로 완료했다. 재CAS·강제 재시작0이다.

DB TLS verify-full·REPEATABLE READ READ ONLY 전후 비교에서 schema064의149객체 지문,
역할5·명령 상태 수·원래 DB Pod/container/restart0·PVC와 공유 Secret 비release digest가 같았다.
기존 원장/Credit/Unknown을 바꾸거나 해제하지 않았다. 새 자격 발급/reader 활성화·DB migrate·
RBAC/host/GPU·원문 반출·wheel/image 재빌드/반입0이다. 이는 **idle image 전환**이며
in-flight 장애/운영 공동 복구·실제 LWS/GPU 비영 중앙 정산·첫 배포판/RC 수용은 아니다.

## 계약·구현

`scripts/pilot_access_runtime_transition.py`의
`gpu-platform-pilot-access-runtime-transition/v1`은 기존 Installer/hash-chain·writer lock·
private descriptor guard·내구 intent·정확한 replace·Ready 검사와 API-only projection helper를 재사용한다.
새 회계기나 실행/반환 권위는 만들지 않는다. 현재 계약은 동일 schema064/v0.829의 image/release 전환이다.

새 plan에는 자격/Secret data를 복사하지 않는다. 원래 parent의 경로/hash/head/접근 Secret UID,
공유 data/비release digest, 원래4개 spec/UID와 정확히 도출한 desired spec·공개 release manifest를 결속한다.
접근 bytes는 검증한 부모로부터 메모리에서만 상속한다. 과거 parent plan/journal/receipt는 편집하지 않는다.
부모 조회는 반복 hash/깊이16 경계와 정확한 event/intent/receipt를 검사한다.

prepare는 현재 신원/권한·접근 Secret의 같은 UID/body·source/spec를 두 번 검사한다.
dry-run/apply도 매 경계에서 현재 subject·cluster/namespace/node UID/boot·권한과 전체5개 상태를 재검사한다.
공유 release Secret1개 다음 API/worker3개 순서의 prefix만 허용하며 타인이 만든 desired를 채택하지 않는다.
각 effect 전에 원래 UID/RV/request digest를 fsync하고 기존 hash-chain에 ReplaceIntent를 기록한다.
응답 유실 후 원래 desired가 확인되면 재실행하지 않으며, effect 전 RV가 바뀌면 status-only 변경도 rebase하지 않는다.

reader 세대 전환과 runtime 전환이 같은 부모의 writer lock을 사용한다.
완료 runtime history는 이후 reader 세대의 정식 부모로 사용할 수 있다. 단순 Ready/명령 exit0만으로는 부모가 아니며,
정확한 Session1/ReplaceIntent5/PhaseComplete6와 원래 Secret UID·Ready receipt가 필요하다.
Ready 미충족은 accepted=false이며 verify는 클러스터 쓰기 없이 읽기와 로컬 완료 기록만 한다.
receipt 기록 직후 중단도 기존 receipt를 검증해 재개한다. writer 배제는 이 같은 부모/운영 경로 범위이며
별도 Kubernetes writer나 전체 클러스터를 전역 잠근다는 주장은 아니다.

## 실행 안내

저장소의 package 경로가 설정된 개발 Python을 사용한다. 아래 경로/해시는 운영자가 현재 증거에서 고정하며,
자격 내용은 인자로 전달하지 않는다. 모든 출력 디렉터리는 새 owner-private `/tmp` 경로다.

```bash
python scripts/pilot_access_runtime_transition.py prepare-live \
  --kubeconfig /tmp/current-kubeconfig \
  --previous-plan /tmp/accepted-reader/plan.private.json \
  --previous-sha256 ACCEPTED_PARENT_SHA256 \
  --directory /tmp/new-runtime-transition \
  --release-manifest /tmp/reviewed-image/release.json \
  --image REVIEWED_IMAGE_REF --image-id sha256:REVIEWED_IMAGE_CONFIG_SHA256 \
  --release v0.829
python scripts/pilot_access_runtime_transition.py dry-run \
  --kubeconfig /tmp/current-kubeconfig \
  --plan /tmp/new-runtime-transition/plan.private.json --expected-sha256 PLAN_SHA256
python scripts/pilot_access_runtime_transition.py apply \
  --kubeconfig /tmp/current-kubeconfig \
  --plan /tmp/new-runtime-transition/plan.private.json --expected-sha256 PLAN_SHA256
python scripts/pilot_access_runtime_transition.py verify \
  --kubeconfig /tmp/current-kubeconfig \
  --plan /tmp/new-runtime-transition/plan.private.json --expected-sha256 PLAN_SHA256
```

현재 원래 부모는 `/tmp/gp-reader-rotation.maS2AA1a/actual/supply/plan.private.json`/20b36550,
head2c701b90·접근 Secret UID70a62758이다. 새 완료 부모는
`/tmp/gp-runtime-link.IRMTHoZM/live-plan/plan.private.json`/
`32e2fe5c774f1f6ad0d69ef7c7654fb08cf94dc796de546804efb58d6c30b492`,
head `8ca52004111ba5542e8ae1499ed81027cbbfdb99f3b721a2da6219a9222db5b8`이다.
기존20b36550을 현재 source/spec의 직접 guard로 다시 사용하거나 과거 이력을 고치지 않는다.
다음 reader 세대는 새 완료 부모를 지정한다. 현재 보존 token은 만료됐으며 image 전환이 token 재발급/활성화를 뜻하지 않는다.

현재 제품 image는 `gpu-platform-pilot-runtime:local-v0829-recovery-c34b29e`,
config ID `sha256:f542c21eda0bc6076c6260ce0a42ac3db3491f36cba4779a2ef7f756f1e5865e`다.
Deployment UID4개와 DB UID06a7eb90은 유지했고 새 API Pod UID는a5e1d388,
worker는a8555727, user-serving은400da52a, serving-scope는16880674다.
정확한 전체 UID/controller/image/count는 private `runtime-ready.private.json`에 보존했다.

## 시험·감사

최종7파일 **444수집/444 call/444통과**(신규31/기존413),1332phase·JUnit159.364초·
실패/오류/skip0·경고2·원래 pytest/driver exit0·source4021 전후 동일이다.
전체 프로젝트 수집/실행0이다. 새 `/tmp/grl-test.JOJFTRHf` fixture는 pidfile0·보존35DB 접촉0이다.
신규31은5경계×effect 전/후 유실10, RV rebase 거절, 권한/UID/spec/source/reader drift,
부분 전환 후 권한 회수/재개·4경쟁자·child exit73/새 process 재개·receipt/history 변조 및
실제 다음 reader 세대의 합성 CREATE/API CAS/verify를 포함한다. 합성시험은 live 물리 권위가 아니다.
후속 세대의 실제 cluster TokenRequest/CREATE/activate는 이번에 실행하지 않았다.

candidate22통과와 수정 중31수집/30통과/1실패 및 선택1통과는 최종444에 합산하지 않는다.
중간1실패는 합성 runner가 `auth can-i create`를 실제 CREATE로 오인한 fixture 결함이며 보정 후 전수 회귀했다.
실제 클러스터 CAS 실패로 기록하지 않는다.

private 감사 `/tmp/gp-runtime-link.IRMTHoZM/audit-result.json` SHA
`2b585dfc43899166772a0ec3271879c684181287b8cea5552677f30b3bff409b`/903자료에
원래 명령·collection/phases/JUnit·dry-run/intent/history/Ready·DB digest 비교를 보존했다.
직전78/152와 원래 reader223자료·도구161·packaged877/기존 wheel7을 재대조했다.
SQL001..064·uv.lock·원본11 hash/동결45는 보존한다.

## 다음 개발·시험

완료한 image 공급/이번 전환을 반복하지 않는다. 다음 필수는 P1의 원래 적격 물리 복구 또는
구체 공유 위험 분리→같은 LWS/실제 GPU 비영 중앙 정산·지원 다중노드와 P2 live 전체 사용자 여정이다.
필요한 bounded reader 재공급은 새 완료 runtime 부모에서 기존 공식 세대 경로를 이용한다.
과거 signed Close/FD 공백·Unknown/tenant 차단을 새 source/tenant/SQL/timeout으로 우회하지 않는다.
source365 지정 두 파일/목적지 명시 반출 승인과 같은 과거235 DB/archive/key reference·epoch/철회 공동 복구는 별도 잔여다.
P3 고정 규모·동시/in-flight 장애·운영 공동 복구/custody/RPO-RTO·최종 안정 전체 회귀/runbook/RC도 남는다.
**첫 배포판 미완료**다.
