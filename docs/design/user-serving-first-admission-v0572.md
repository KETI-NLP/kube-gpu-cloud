# 사용자 LWS 최초 admission 자동화 — v0.572

기준 `f953ac8` / schema062. [직전 실제 공급](runtime-current-retention-host-supply-v0571.md)의 source570/payload706·source13/4를 재사용한다. 변경은 운영 스크립트와 시험이며 package/native/SQL/lock 변경이나 재공급은 없다. [이번 검증](../evidence/user-serving-first-admission-v0572-2026-10-12.json)은 로컬 API/DB/worker와 합성 Kubernetes, 실제 pilot **조회**를 구분한다. 실제 whole/GPU/반환/정산 수용이나 첫 배포판 완료가 아니다.

## 구현과 순서

`scripts/admit_user_serving.py`는 새 coordinator 권위·실행 profile·source·원장·회계기 없이 기존 Client/API와 순수 compiler를 호출한다. 같은 중앙 current 권한/CAS/멱등성/원자 quota·Credit·감사·불변 이력이 실행을 심사한다.

1. 예약 **전에** 원래 host actor/credential/manager·primary·kubelet FD와 실패 원복 경로를 준비한다. 독립 route pin·draft·policy·기존 NetworkPolicy UID/spec hash·네 개의 명시적인 idempotency key·분리 사용자/운영자 자격을 준비한다. 이 스크립트는 host actor를 만들거나 채택하지 않는다.
2. 새 private `/tmp` transcript를 독점 생성하고 공식 GET으로 같은 Draft/revision/plan/intent를 확인한다. 기존 output이나 Reserved/ExecutionPending/Stopped/Unknown에서 재실행·다른 output으로의 자동 채택을 거절한다.
3. 사용자 `reserve` → 반환 revision으로 운영자 `prepare` → 실제 group GET을 연속 호출한다. 미래 group/attempt/Pod UID·binding·deadline·digest를 미리 만들지 않는다.
4. 실제 중앙 group/binding과 독립 draft/policy로 **기존** `compile_user_group`를 다시 실행한다. 기존 route contract의 group/attempt/runtime/manifest hash·유효기간 여섯 필드만 현재 응답에 연결한다. `issued_at`은 현재 시각, `expires_at`은 실제 runtime/deadline 이하이며 서버가 독립 재검사한다.
5. 기존 compiler로 해당 group의 NetworkPolicy spec을 작성한다. 현재 cluster UID·namespace UID/Active·원래 policy UID/spec hash를 전부 읽고 검사한 뒤, UID와 resourceVersion을 test하는 JSON Patch로 `/spec`만 CAS 변경한다. isolated는 1개, gateway/control은 3개다. 정책 생성·삭제·scope baseline 변경·RBAC 확대·재시도는 없다. 단순 static pin만으로는 실제 group selector를 만들 수 없으므로 이 단계가 필요하다.
6. 기존 운영자 route 등록(generation0) → 실제 prepare revision의 사용자 start를 호출한다. 정상 결과도 `start_requested=true / dispatch_confirmed=false`이며, LWS/Pod/CRI/GPU 준비 완료로 표시하지 않는다. 실제 Submit/Create는 **기존 worker**가 at-most-once로 처리한다.

`reserve`의 시작 창과 `prepare`가 만든 group의 `start_before`(30초)를 연장하지 않는다. 원래 FD 수명 준비와 제품 공급을 예약 후에 하거나, tool 왕복으로 수동 단계를 수행하지 않는다. NetworkPolicy와 중앙 API 사이의 분산 원자성을 주장하지 않는다. 각 외부 mutation 전에 intent, 응답 후 result를 private 0600 파일과 fsync로 기록하며, transcript는 감사용 조정 기록이지 새로운 상태 권위·fence·복구 허가가 아니다.

## 오류·재시작·보안

입력 파일뿐 아니라 output의 모든 parent component도 기존 `opened` 검사로 확인한다. symlink나 `..`로 private `/tmp` 목적지를 우회하는 경로는 HTTP 전에 거절하고, 기존 output을 덮어쓰지 않는다.

응답 유실, CAS 경쟁, 권한 철회, 기한 만료, 원래 UID/spec 변경 시 후속 mutation을 중지한다. 실제 PATCH나 POST가 반영됐을 수 있으므로 실패를 미전송으로 해석하지 않는다. 같은 output의 재기동은 mutation 전에 거절하고, 새 output도 현재 non-Draft 상태를 거절한다. 기존 GET/group events/route/worker journal을 조회하여 판정한다. timeout/오류에 대한 자동 stop·refund·Unknown/slot 해제·새 프로젝트 우회·policy rollback은 없다. 정책 원복도 별도로 현재 UID/RV/권한과 다른 실행의 영향을 확인해야 한다.

CLI는 HTTPS, 명시적 CA와 분리된 private token 파일, 응답 크기/duplicate JSON 검사, TLS hostname 검증과 TLS1.2 이상을 사용한다. 기존 Client의 trust-env=false/redirect 미추종을 유지한다. Kubernetes URL은 native API 또는 **명시적인 Rancher proxy prefix**를 허용한다. 자격을 argv 값/환경·stdout·오류에 넣지 않으며 실패 메시지에는 원격 exception 내용을 표시하지 않는다. Native executor의 GET-only 자격을 정책 PATCH 권한으로 간주하지 않는다. 별도 기존 Kubernetes 운영 자격이 해당 exact policy PATCH를 허용해야 한다.

호출 예시의 파일은 사전에 독립 검토한 private 파일이다. route-pins는 기존 route JSON에서 `group_id`, `attempt_id`, `runtime_sha256`, `manifest_sha256`, `issued_at`, `expires_at`만 제외한 값이다. policy-hashes는 사용할 `network_policy`(gateway/control은 `gateway_policy`, `client_policy` 추가)의 **변경 전** spec canonical SHA256이다. 삭제/재생성한 UID나 현장 GET 결과를 자동으로 새 승인 pin으로 삼지 않는다.

```bash
python scripts/admit_user_serving.py \
  --url https://product.example.internal \
  --ca /tmp/reviewed/api-ca.pem \
  --owner-token /tmp/reviewed/owner.token \
  --operator-token /tmp/reviewed/operator.token \
  --kubernetes-url https://cluster.example.internal/k8s/clusters/local \
  --kubernetes-ca /tmp/reviewed/cluster-ca.pem \
  --kubernetes-token /tmp/reviewed/kubernetes-operator.token \
  --deployment-id DEPLOYMENT_UUID --profile-id CURRENT_PROFILE_UUID --revision 1 \
  --draft /tmp/reviewed/draft.json --policy /tmp/reviewed/policy.json \
  --route-pins /tmp/reviewed/route-pins.json \
  --policy-hashes /tmp/reviewed/policy-hashes.json \
  --keys /tmp/reviewed/keys.json --output /tmp/fresh-admission-transcript
```

## 검증과 남은 실제 수용

집중 보정 전 21개 실행의 14 통과/7 실패와 보정 후 26 통과는 보존하며 최종 회귀에 합산하지 않는다. 첫 실패는 예비 fixture group selector를 실제 group 정책으로 바꾸지 않은 경로, 불변 deployment 수정 시도, pure fixture의 state/시각 기대 오류였다. 기존 제품 guard를 완화하지 않고 실제 group 기반 정책 CAS를 구현하고 fixture를 보정했다.

예비 관련234 실행의 233 통과/1 실패는 symlink 거절의 실제 `OSError(ELOOP)`를 다른 예외로 기대한 TEST 오류였다. 거절은 유지하고 기대값을 보정한 중간234 통과도 최종에 합산하지 않는다. 이후 output parent 검사와 거절2개까지 포함해 고정된 최종 소스로 다시 관련 회귀/전체 collection을 수행한다.

최종 관련9파일 **236 수집/실행/통과**(신규40·JUnit290.786초·동일 source/collection-JUnit exact·fail/error/skip0·경고2), 전체577파일 **16,562 수집만/전수 실행0**이다. 새 /tmp PostgreSQL은 종료했다. Kubernetes 양성·UID/정책 PATCH·Submitted·Create 응답 유실 Unknown은 모두 **합성**이다. 실제 GPU allocation/fence, NRI 물리 권위, head/ACK 기반 반환, 비영 회계 수용으로 해석하지 않는다.

이번 실제 pilot은 기존 공식 API/CLI TLS와 native DB TLS READ ONLY 조회만 수행했다. 제품 image523·같은 제품/API·DB Pod/Secret·node/helper 신원·Ready3/placement2/Draft1/policy2/Credit·중앙 빈 상태를 전후 대조한다. 실제 NetworkPolicy PATCH/예약/start/worker create·Pod/RBAC/host/키·source CAS·GPU·kubelet signal·SQL 쓰기0이다. 보존35DB·Unknown/Credit/slot 강제 해제0이다.

**다음 개발·시험:** 같은 설치570/source13·4/현재 scope3·placement2에서 fresh original actor를 새로 만들고 종료한569 owner를 채택하지 않는다. 예약 전에 actual entry/check/checked route 전환·원래 kubelet pidfd signal·fresh supervisor handle·exact route restore·원래 manager/primary/credential 전 수명에 대한 한 실행 driver를 준비한다. 이 admission 자동화 뒤 기존 worker가 만든 **Submitted LWS/실제 scheduled Pod UID/rank/node**만 member wire에 연결하고 양 노드 first whole/SELF/GPU를 수행한다. 그 뒤 독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 usage/release/원장/Credit/실제 다중 노드 학습·추론 → 같은 설치 P2 공식 사용자·복구 → P3 운영/RC/최종 전수다. 완료된 공급/metadata-only 준비를 새 진척으로 반복하지 않고, 같은 승인 범위는 재질의하지 않는다. 불확실 원본 보유는 복구 완료가 아니다.
