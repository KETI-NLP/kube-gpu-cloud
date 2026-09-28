# v0.239 owner-mediated exact scope operator

2026-09-28 KST. [현재 상태](status.md),
[검증 기록](../evidence/release-pilot-scope-owner-operator-v0239-2026-09-28.json),
[남은 티켓](../handoff/sol-development/04-remaining-work.md)을 함께 본다.

## 목적과 권한 경계

v0.238에서 scope worker 신원은 분리했지만 Kubernetes namespace·Queue·RBAC을 만드는 cluster-wide `create`를 제품 SA에
위임하지 않았다. 이번 구현은 제품 API가 현재 관리자 권한과 CAS로 이미 DB에 계획·enqueue한 **단일 command**만 owner
kubeconfig가 로컬에서 실행한다. operator는 새 scope를 계획하거나 Apply/Reconcile/Delete action을 만들지 않고, 다른 scope나
후속 command를 claim하지 않는다. kubeconfig/token은 제품 Pod·Secret·DB·receipt에 복사하지 않는다.

## 불변 plan과 exact command

`verify_stored_plan`은 저장 plan의 cluster/resources/nodes/network/reference/TTL과 ownership token으로 11개 manifest를 다시
렌더링한다. plan hash, ordinal·kind·name, collection/object path, 전체 desired body, 각 digest annotation을 DB 원문과 비교한다.
worker는 매 외부 요청 직전에 이를 재검사하고 owner 실행에서는 준비 descriptor의 plan hash와 전체 object path/body digest
목록까지 같은 transaction snapshot에서 다시 고정한다. 불일치하면 Kubernetes 요청 없이 command와 scope를 `Failed`로
끝내며 불변 `PlanIntegrityFailed` event를 남긴다. 검증 뒤 동시 DB 변경이 생겨도 외부 요청에는 이미 고정한 본문만 사용한다.

repository claim과 TTL cleanup은 선택적 scope/command ID filter를 지원한다. 일반 제품 worker는 기존 전체 queue 동작을
유지하지만 owner operator는 준비한 command ID만 claim하고 exact command 실행에서는 새로운 TTL command를 자동 생성하지
않는다. live lease는 뺏지 않으며 만료 lease만 기존 로직으로 `Reconcile` 전환한다. response loss는 Unknown→GET으로 확인한
뒤에만 진행하고 POST를 재전송하지 않는다. 새 command가 준비 command 뒤에 생기면 기존 descriptor는 폐기된다.

## owner-private prepare/execute/verify

`run_release_pilot_scope_operator.py`는 세 단계와 별도 `proxy-check`를 제공한다.

- `prepare`는 private DB URL file과 kubeconfig를 열고 expected subject, cluster UID, API가 반환한 plan SHA를 비교한다. DB
  snapshot→cluster UID GET→동일 DB snapshot을 요구하고 새 0700 directory에 O_EXCL/fsync 0600 `plan.json`을 쓴다.
- `execute`는 descriptor digest와 현재 immutable plan/command를 다시 확인하고 최대 1~128 turn에서 기존
  `ServingScopeWorker`를 실행한다. terminal 상태에서만 0600 `receipt.json`을 쓰며 실패 terminal은 exit2 대상이다.
- `verify`는 DB/cluster 접촉 없이 plan/receipt의 exact key와 digest chain을 검증한다.
- `proxy-check`는 kube-system exact GET 하나로 subject와 cluster UID만 확인한다.

kubectl은 private kubeconfig의 열린 FD를 상속하고 0700 임시 directory의 Unix socket에서만 proxy를 제공한다. proxy와 client
양쪽이 plan에서 계산한 exact collection/object path를 제한하며 허용 method는 GET/POST/DELETE뿐이다. PUT/PATCH 및
exec/attach 같은 다른 path는 도달하지 못한다. 응답은 identity encoding·JSON·1MiB·10초로 제한한다. 종료 시 proxy와 socket
directory를 정리한다. 실패 CLI는 예외 타입만 출력하며 private 입력값이나 연결 오류 본문을 반사하지 않는다.

## 검증 결과와 미수용 범위

새 임시 PostgreSQL과 Fake Kubernetes에서 exact scope 선택, 다른 pending scope 보존, create response loss 뒤 동일 descriptor
재시작, live lease 경쟁 차단과 expired lease GET-first 복구, extra DB object 삽입 차단, 후속 command 교차 금지, replacement
UID DELETE 거부, 준비 plan hash/object 목록의 외부 호출 직전 고정, private plan/receipt와 digest 변조, proxy
FD/path/method 제한을 검증했다. 기존 scope lifecycle과 합쳐 **29/29** 통과했다. 첫 제한 sandbox 실행의 PostgreSQL
socket setup error20은 제품 실행 전 환경 실패로 분리했다. 추가 pin 시험 작성 중 event JSON 컬럼을 `data`로 잘못 조회한
실행은 28 pass/1 fail이었고, 실제 불변 컬럼 `body`로 고친 재실행을 위 29 pass 결과로 기록했다.

실제 pilot에서는 current owner subject `user-25cp2`, cluster UID
`6ed4093c-ef08-4bab-947c-d60283ac91d1`을 새 CLI의 exact UDS proxy로 GET1회 재검증했다. 허용 path1, cluster mutation0이다.
실제 DB scope command·namespace/Queue/RBAC/LWS·usage/release·원장·Credit·GPU 변경은 아직0이다. 따라서 이번 결과는 실제
scope provisioning이나 사용자 LWS 수용이 아니다.

전체267파일을 네 비중복 shard(101/66/45/55)로 실행해 1,956/1,008/1,057/1,163, 합계 **5,184/5,184**가 통과했다.
실패·오류·건너뜀0, shard별 기존 경고2이며 종료 뒤 임시 PostgreSQL process/directory와 proxy directory는0이다.
Ruff/format805파일, 제품 mypy436소스와 operator script, compileall, 원본11hash/268요구행/2,978링크 design check도
통과했다. 이 로컬 전체 결과는 actual scope/LWS/회계 수용을 대신하지 않는다.

## 다음 필수 티켓

제품 OIDC API/CLI로 현재 node와 CPU-only 자원에 맞는 새 scope plan과 Apply command를 만들고, private PostgreSQL tunnel과
scope-worker DB role을 사용해 prepare descriptor를 고정한다. owner operator로 11개 객체를 실행한 뒤 UID/spec/owner를
독립 GET하고 actual namespace에 v0.237 exact route RBAC을 설치한다. 이어 새 사용자 token으로 LWS 생성→진척/ETA→중지와
기존 중앙 usage/release·원장·Credit 정산을 response loss/worker 재시작/UID cleanup까지 검증한다. 성공 뒤 지원 GPU
P1-V2, 제한 kubeconfig, managed backup/RPO/RTO와 P3 수용으로 진행한다.
