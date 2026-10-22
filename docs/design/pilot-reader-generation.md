# P2 — 같은 설치의 bounded reader 자격 세대 재공급

2026-10-22 / 기준 `26ae0e5` / v0.829 후속 / schema064 유지.
[현재 상태](status.md) · [검증](../evidence/pilot-reader-generation-2026-10-22.json) · [직전 실제 초기 공급](pilot-access-actual.md).

후속 [동일 만료 전 MAC의 철회·API 재시작](pilot-same-mac-restart.md)·[검증](../evidence/pilot-same-mac-restart-2026-10-22.json)에서 같은 세대/키를 유지한 새 진단 lease의 실제403·API Pod 교체 후 동일 자격403을 수용했다. 아래 최초 세대 공급 당시 결과는 보존한다. 원래 오래된 MAC를 복원했다는 뜻은 아니며 native LWS/GPU/client-go 수용은 여전히 남는다.

## 구현 계약과 범위

`scripts/rotate_pilot_access_supply.py`의 `gpu-platform-pilot-reader-generation/v1`은 **완료된 이전 plan/history → 새 immutable 접근 Secret1개 → 원래 API의 Secret 참조1곳 CAS → 별도 native verify**다. 기존 초기 공급의 현재 권한/대상 검사·CREATE 이력/단일 writer·내구 ReplaceIntent·멱등 재생을 재사용한다. 초기 계약은 호환 유지한다. 제품 package·SQL·중앙 회계/권위·image/wheel은 변경하지 않는다.

이전 세션은 원래 `plan.private.json`/hash와 정확한 Session/CreateIntent/Created/ReplaceIntent/PhaseComplete 각1개, Secret body/UID, CAS intent와 완료 spec/hash-chain을 요구한다. 빠진 history를 새로 만들거나 foreign Secret을 채택하지 않는다. 부모 plan/head/UID는 새 plan에 결속하고 효과 직전마다 다시 검사한다. 미완료 이전 세대는 원래 이력에서 먼저 조정해야 한다.

바꿀 수 있는 것은 **reader token 바이트와 새 epoch**뿐이다. 원래 reader ID·group/LWS/namespace/SA UID·endpoint/CA·cluster issuer key/epoch·선택 probe·설정 조각·공유 Secret 데이터·worker3 UID/spec·API 나머지 spec을 보존한다. 새 Secret 이름은 부모 plan과 새 데이터 digest로 결정한다. 기존 immutable Secret을 patch/delete/재생성하지 않고 부모 이력과 함께 보존한다. 세대 연쇄도 같은 계약을 쓴다. 과거 epoch 재사용은 기존 중앙 append-only 검사에 의해 거절된다.

이전 token의 인증 성공이나 이전 API Ready는 **복구 준비의 전제 조건이 아니다**. 새 입력은 기존 factory/current 검사로 검증하며 TokenRequest·native probe·중앙 verify/activate는 별도 명시 단계다. 이 operator는 token 자동 발급/무한 갱신기나 중앙 활성화 우회기가 아니다. 유실 CREATE의 부재로 재생성하지 않는다. CAS 전 유실은 원래 RV에만 재전송하며 새 RV rebase·자동 rollback/삭제는 하지 않는다. 부분 세대와 intent를 보존하고 같은 plan/history로 조회·조정한다.

```bash
python -m scripts.rotate_pilot_access_supply prepare-live \
  --previous-plan /tmp/private/accepted/plan.private.json \
  --previous-sha256 PREVIOUS_PLAN_SHA256 \
  --access-inputs /tmp/private/new-reader-inputs.json \
  --kubeconfig /tmp/private/kubeconfig --directory /tmp/private/new-generation

python -m scripts.rotate_pilot_access_supply inspect \
  --plan /tmp/private/new-generation/plan.private.json --expected-sha256 PLAN_SHA256 \
  --access-inputs /tmp/private/new-reader-inputs.json --kubeconfig /tmp/private/kubeconfig
```

같은 pins로 `apply`, 별도 `verify`를 수행한다. 최초 공급을 다시 실행하거나 새 output으로 불명 세대를 우회하지 않는다. source 운영 CLI이며 현재 image의 새 console entrypoint라고 표시하지 않는다.

## 실제 pilot 수용

현재 주체/cluster·namespace·node UID/boot·Ready4·원래 Secret·reader5 exact RBAC·DB Pod/container/restart/PVC와 허용 효과를 읽기 전용으로 확인했다. 같은 SA에 **TokenRequest1회/3600초**와 같은 reader ID의 새 epoch를 준비했다. 원래 issuer key/epoch와 CA를 그대로 참조했으며 원본 공유 DB/TLS/bootstrap Secret 사본을 파일로 내보내지 않았다. 공식 native probe는 새 credential의 인증·제한 권한을 확인했다. 새 RBAC/host/tenant/agent/source/GPU 실행0이다.

공식 prepare-live/inspect/apply/verify/동일 plan 재생은 모두 exit0이다. 새 Secret `gpu-platform-api-access-90f8784e209bfa5713e078c0` UID `70a62758-8c36-4ed1-bf29-f3c83ef0675a`, plan SHA `20b36550b751d0d20c626406bf7bbcf468ef5bfcdf76e39638e458aee1728931`, 동일 replay head `2c701b906a17403a67555d350f41d72f0e1c74dfebf0825094ff83842ec77c22`다. 원래 API Deployment UID는 유지됐고 새 Pod UID `07bd9558-f1c6-457e-9acb-eb24a29d9a15`/generation17·같은 image85c34049의 Ready를 검증했다.

공식 TLS API/CLI에서 원래 issuer revision1/key/epoch 보존, 같은 reader ID의 새 epoch `5b956617-b5d1-4568-8a1f-97db871d9ea2` verify→activate/revision6·활성화 멱등 재생을 확인했다. 직전 사용자 lease `871b592e-27ac-4f36-9f06-e980dd8019c7`는 **API 교체 후에도 Revoked/credentials_available=false**, fresh owner/nonowner 발급403이다. 새 lease를 만들어 결과를 대체하지 않았다. 이는 동일 옛 MAC token의 재시작 후 거절을 시험했다는 뜻은 아니다.

수용 시점 reader proof 만료는 `2026-10-22T13:22:27.135896Z`(300초), native token 만료는 `2026-10-22T14:14:59+00:00`다. 현재 시각의 유효성을 다시 확인해야 하며 영구 Active로 취급하지 않는다. 중앙 epoch 대체가 **옛 SA bearer를 Kubernetes에서 즉시 철회했다는 증거는 아니다**. 보존한 옛 token은 원래 만료/서버 정책을 따른다. 파일/Secret 삭제로 철회를 대신하지 않는다. 고정 origin에 대한 실제 client-go 도달 수용도 아니다.

별도 RO 검증에서 Ready4·공유 Secret UID/data·worker3 UID/spec·이전 immutable Secret UID/data·reader5 UID/exact RBAC·원래 DB Pod/container/restart/PVC를 보존했다. 기존 TLS READ ONLY 비교기로 금융/예약/quota **18테이블·원장/Credit/잔액이 원래062 백업과 동일**함을 확인했다. 새 dump/SQL 쓰기0이다. 중앙 reader revision/감사 이력의 의도한 변경은 회계 변경과 구별한다. 직접 소유한 tunnel은 종료했고 임시 OIDC 파일1개는 제거했다(서버 철회 주장은 없음).

## 시험·실패·보존

최종10파일 **295수집/295 call/295통과**(신규24/기존271)·885phase·JUnit193.781초·실패/오류/skip0·경고2·원래 pytest/driver exit0이다. source3983 전후 동일·새 `/tmp/g108t.ib3x0zYN` fixture pidfile0·전체 프로젝트 수집/실행0이다. simulator는 실제 Secret/API 효과의 권위가 아니다. LOCAL TLS/새 /tmp DB의 중앙 reader epoch/철회/재시작 회귀와 위 실제 pilot 수용을 구별한다.

신규24사례는 token/epoch 한정·이전 세대 보존·반복 연쇄·NotReady 복구 준비·변조/현재 권한/UID/spec 거절·응답 유실4종·CAS rebase 금지·동시8실행 한 publication·CREATE 직후 실제 child exit73/다른 process 재시작 등을 검증한다. 초기 두 후보의 시험 helper/빈 lock 검사 오류(각40통과+19/20 setup오류)는 보존하며 최종에 합산하지 않는다. 보정21/78 통과 후보도 합산하지 않는다. mypy의 첫 잘못된 이중 module 이름 호출 exit2는 최종 module/standalone 성공과 구별한다.

private 감사 `/tmp/gp-reader-rotation.maS2AA1a/audit-result.json`, SHA `c513a348e51654bf642a1387e63d4cb899b27633bd03f723b2ca33e836bb5a26`,223참조다. 직전 감사358의 모든 원문/이전 이력·도구161·SQL001..064/uv.lock/원본11/동결45를 보존했다. 운영 DB35 접촉·강제 Unknown/Credit/slot 해제0이다.

## 다음 필수 개발·시험

P1 원래 실행은 종료됐고 원래 signed Close/보유 kernel FD가 없어 현재 복구 계약에 부합하지 않는다는 기존 자료를 대조했다. 같은 journal 검색이나 새 서명으로 과거 공백을 메우지 않았다. **원래 적격 물리 복구 증거 또는 구체 물리 위험 분리 → 현재 LWS UID chain·실제 GPU/비영 중앙 정산·지원 다중노드**는 여전히 필요하다. 원래 LWS 부재/그룹 ApiAbsent·예약 미해제를 새 source/tenant/SQL로 우회하지 않는다.

P2는 실제 native LWS/StatefulSet/Pod 요약 성공·CA/주소/UID 교체 거절·고정 origin/client-go와 **유효한 동일 MAC 자격의 철회 후 제품 재시작 거절**이 남는다. 이번 세대 공급과 API 교체 후 신규 발급403은 반복 개발하지 않는다. P3 고정 규모·동시/in-flight 장애·외부 key/epoch 회수/custody/RPO-RTO·최종 안정 전체 회귀와 첫 배포판/RC는 미완료다.
