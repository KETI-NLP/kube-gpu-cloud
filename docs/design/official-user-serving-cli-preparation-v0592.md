# v0.592 — 첫 사용자 추론의 공식 CLI 준비 절차

현재 적용은 [v0.593 실제 등록·revision 구분·catalog 자격 차단](official-user-serving-foundation-v0593.md)을 우선한다. 아래 정책 승인 대기는 해소되었고 policy/Draft/placement는 게시 완료다. `profile.revision`은 Draft current+1/Reserved current이며 `placement-publish --revision`의 registry generation과 별개다. 이 metadata를 예약/실제 GPU 수용으로 읽지 않는다.

기준 `c9af3b5` / schema062. [검증](../evidence/official-user-serving-cli-preparation-v0592-2026-10-12.json). 이번은 기존 명령 경로 검증과 runbook 정리다. 제품 코드·package/image·정책/권한/예산·클러스터/host 변경은 없다. v591의 특정 정책 변경 승인은 아직 대기 중이고, 아래 쓰기 명령은 **승인 후에만** 수행한다. 실제 P1/P2 전체 수용이나 첫 배포판 완료가 아니다.

## 이미 존재하는 공식 경로

개인 임시 `Client` driver를 새 준비 도구로 승격하지 않는다. 다음은 기존 설치 source25ea357/image586의 `gpuctl` 명령이다. 설치된 API Pod의 원래 UID/image에서 help6을 직접 확인했고, 같은 installed CLI/pinned loopback TLS로 현재 정책·Credit·사용자 Draft 목록·사용자 quota의 GET4를 수용했다. help는 요청 스키마 존재 증거이며 정책 게시/사용자 실행 증거가 아니다.

공통 옵션은 명시 HTTPS URL, 별도 private token 파일, CA 파일/독립 SHA256이다. 같은 인증서 Host/SNI와 실제 TCP 목적지만 분리할 때는 기존 `--connect-address 127.0.0.1`을 사용한다. 토큰 값을 argv/stdout/환경에 넣지 않는다. user와 operator 자격은 별개다. 아래 `/private/...`와 ID/SHA는 독립 검토한 입력의 자리표시자이지 현재 자격/미래 K8s UID를 만드는 명령이 아니다.

```bash
# 승인된 변경만 operator로 게시. policy JSON: {policy, enabled, reason}.
gpuctl --url https://API_SNI --token-file /private/operator.token --ca-file /private/api-ca.pem --ca-sha256 CA_SHA user-workload publish-policy /private/policy.json --revision 1 --key REVIEWED_POLICY_KEY
# 같은 user의 실제 선택 이미지/argv/자원. 반환 deployment ID를 기록한다.
gpuctl --url https://API_SNI --token-file /private/user.token --ca-file /private/api-ca.pem --ca-sha256 CA_SHA serving create-user-draft /private/draft.json --key REVIEWED_DRAFT_KEY
# placement JSON: {profile, reason}; 실제 반환 deployment ID와 현재 객체 pin 사용.
gpuctl --url https://API_SNI --token-file /private/operator.token --ca-file /private/api-ca.pem --ca-sha256 CA_SHA serving placement-publish ACTUAL_DEPLOYMENT_ID LOGICAL_PROFILE_ID /private/placement.json --revision 0 --key REVIEWED_PLACEMENT_KEY
gpuctl --url https://API_SNI --token-file /private/operator.token --ca-file /private/api-ca.pem --ca-sha256 CA_SHA serving placement-check ACTUAL_DEPLOYMENT_ID LOGICAL_PROFILE_ID --revision ACTUAL_DEPLOYMENT_REVISION --generation ACTUAL_PUBLICATION_GENERATION
gpuctl --url https://API_SNI --token-file /private/user.token --ca-file /private/api-ca.pem --ca-sha256 CA_SHA serving preflight ACTUAL_DEPLOYMENT_ID
```

`placement-publish --revision`은 **registry generation**(최초0), `placement-check --revision`은 실제 deployment revision, `--generation`은 실제 publication generation이다. profile의 revision과 혼동하지 않는다. placement는 같은 user plan/policy hash·현재 cluster/node/namespace·scope11 객체·runtime class·queue·workload SA·baseline/aggregate quota/LimitRange의 알려진 UID를 결합한다. 만료는 현재 scope/정책 이하로 제한한다. 그룹/attempt/Pod UID·container ID·execution deadline은 이 승인 입력에 발명하지 않는다. placement/reserve의 현재 심사는 별도로 계속 수행된다.

이 단계에는 reserve/prepare/route/start·worker dispatch/host runtime/GPU 효과가 없다. GET preflight의 positive 결과는 lease/물리 권위가 아니며 개인 Credit null은 숨김 값을 뜻할 수 있다. 기존 admin 상세와 user quota를 사용한다. 이미 있는 account1M·quota/rate를 다시 생성/변경하지 않는다.

## 응답 유실·재시작과 최초 실행

각 mutation 전에 original key/요청/revision을 private 기록한다. timeout/응답 유실 시 새 key/다른 output/새 Draft를 만들지 않고 기존 공식 get/list/user-spec/placement/history와 해당 원래 key/current 상태로 조정한다. idempotency replay도 현재 권한을 재검사한다. K8s metadata/API404나 preflight로 Unknown/hold/slot을 해제하지 않는다. 문서의 예시를 복구를 위한 자동 재실행으로 사용하지 않는다.

예약 **전에** 같은 original host actor/credential/manager·primary·kubelet FD와 실패 원복을 준비한다. 그 다음 기존 `scripts/admit_user_serving.py`가 실제 reserve→prepare→group/compiled route→정책 UID/RV CAS→route register→start를 첫30초 창 안에 처리한다. 수동 tool 왕복으로 이 창을 늘리지 않는다. 실제 생성/스케줄링은 기존 worker가 담당한다. actual Submitted/scheduled member에만 node-observer-v2를 stage/register/publish하여 observer Ready 뒤 first runtime Create/Start/GPU를 연결한다. 닫힌 원래 owner/합성 UID/과거 이력을 채택하지 않는다.

## 검증 범위·현재 미완료

실제 installed GET4는 policy1/Draft0/기존 account revision1/grant1M/사용자 개인 bucket과 동일 tenant/team/project/pool/physical 상한을 확인했다. 첫 RO harness가 없는 `quota list` 명령을 호출한 실패는 보존하고 실제 `quota show`로 보정했다. 새 token을 발급하지 않았고 private devshm leaf는 제거했다. 실제 정책/Draft/placement write0·actual NRI/GPU/정산0이다.

로컬 공식 CLI 별도 프로세스/loopback API·새 /tmp PostgreSQL과 합성 cluster resolver 관련7파일 **134 수집/실행/통과**·failure/error/skip0·경고2·same source1547/literal JUnit exact다. 전수는 이번 수집0/실행0이며 직전 동일 소스588파일/16,988 수집 증거를 보존했다. 제품 source/native70 변경0·SQL/lock63/원본11/frozen45/서명·직전60증거/private11,983 유지·PG 잔존0/35DB 접촉0이다. 이는 실제 클러스터 사용자 여정/권위 증거가 아니다. 다음 조건은 v591의 동일 project/pool/scope policy1→2(docker.io/AMD+ARM/scope 이하 만료) 및 첫 Draft/placement 특정 승인이다. 이후 위 공식 경로·actual raw/headACK/GPU/기존 정산/다중 노드→same P2/P3/RC/전수 실행으로 이어간다. 이 승인 차단은 두 번째 goal turn이며 현재 독립 검증 진척이 있으므로 blocked로 표시하지 않았다.
