# 최신 제품 image의 실제 pilot 반입 검증

2026-10-02 KST, 기준 `6ef4f3c`, 검증 증분 v0.260, 실제 노드 image v0.259/schema062다.
[증거](../evidence/release-pilot-latest-image-v0260-2026-10-02.json)와 [현재 상태](status.md)를 함께 본다.
최신 Client와 목표 manifest 보정을 포함한 amd64 image를 승인된 workstation1에 실제 반입하고 독립 node
ref/content·비특권 CPU smoke·임시5객체 정리를 수용했다. 제품 rollout·자격 복구·GPU·정산 수용은 아니다.

## 현재 대상과 승인 범위

06:52:33 UTC의 fresh preflight에서 기존 subject `user-25cp2`, cluster/system·trial namespace/node UID·boot,
Ready·cordon·pressure, 임시5개 이름 부재와 기존 helper의 UID/image를 확인했다. 지정14 access review와
helper의 read-only exec 전후 대조를 수행했고 rke2 containerd 경로의 가용82,530,016KiB를 확인했다.
개발 host10.1.92.1:18766과 실행 노드10.1.92.11을 구분한다. 기존 helper 조회와 승인된 containerd image
반입의 host socket 쓰기를 사용했으며 새 observer·RBAC·NRI socket·GPU·Operator 변경은 하지 않았다.

공식 credential materializer·단기 TLS/bearer generator·import plan·dry-run·lifecycle·node verifier·smoke를
재사용했다. private 진단 adapter는 함수 호출과 안전한 receipt 저장만 연결하며 제품 설치의 필수 도구가 아니다.
제품 DB5역할·API CA/키·cursor·전체 client trust 회전과 별도 archive PVC/API 변경은 이 승인에 포함하지 않는다.
기존 자격 노출 사고는 실제 복구 전까지 미해결이며 Rancher credential 회전과 혼동하지 않는다.

## 실제 전송과 image 검증

server dry-run4/4 뒤 임시 ConfigMap·Secret·NetworkPolicy·import Pod를 current 대상/subject/access·내구
journal/head CAS로 생성했다. TLS 서버는 정확한 artifact 하나와10.1.92.11/32만 허용하고420초 상한을 유지했다.
다운로드1과 내구 ACK를 확인했고 `client_received_ack_response_verified=false`는 유지했다.
같은 import Pod는06:56:15 UTC Succeeded/exit0/restart0이며 공식 표식과 UID를 검증했다.

- image ref: `gpu-platform-pilot-runtime:local-v0259`
- config ID: `sha256:a0f36585264bdceabf6be37ae3d7d140831980a301882de601d54511e2bc8340`
- OCI index: `sha256:b86ca8bc3b68c251a34f18115e3c2523e0035bead1b2d1bcd55ce4a551d70917`

gzip120,615,842bytes·tar282,830,336bytes의 SHA는 [v0.259 로컬 후보](release-target-manifest-image-v0259.md)와
exact이며 기존 compressed128MiB 한도를 유지했다. 기존 helper의 독립 ref/content 검사는 현재 platform content의
ready를 확인했다. 이는 amd64 image 반입이며 arm64·CUDA·사용자 LWS·allocation/fence 수용으로 확대하지 않는다.

## CPU smoke와 임시 자원 정리

공식 GPU0·hostPath0·비특권 smoke는06:56:45 UTC Succeeded/exit0/restart0이다. 실제 imageID와 완료 표식이
exact다. import4개와 smoke1개는 저장 known UID·현재 권한·CAS head로 정리하고 각 journal 내부에 receipt를 남겼다.
pending인 두 Pod의 삭제는 같은 journal에서 GET 부재로 확인했으며 추가 DELETE를 하지 않았다.
`reconciled_after_response_loss`는 재개 경로의 분류이고 이번 실제 응답 유실 주입 증거는 아니다.

06:58:33 UTC의 독립 재검사에서 같은 target·helper·임시5개 이름 부재와18766 listener0을 확인했다.
서버 process는 exit0이다. 이후 exact owner/mode/regular 파일 검사 뒤 임시 Rancher token 사본·전송 bearer·
server key 사본3개만 삭제했다. 삭제 사본의 복구나 secure erasure는 보장하지 않는다. 원본 kubeconfig·노드 image·
보호 source/key/outbox·private forensic plan·journal/receipt는 보존했다. bearer가 포함된 private plan은 공개하지 않는다.

## 실패와 회귀 결과

최초 진단 adapter의 bearer 타입·helper digest 형식·credential path 타입이 공식 계약에서 거절됐다.
실패한 최초 dry-run에는 Prepared만 있고 target/POST intent가 없어 객체 생성 전 실패였다. 기존 자격을 검증해
이어갔으며 이 오류를 제품 결함으로 표시하지 않는다. read-only 관찰에 create/delete 전용 helper를 사용한 오류도
진단 코드에서만 보정했다. 최초 node verifier 거절은 구체 코드가 출력되지 않았으므로 원인을 단정하지 않는다.
같은 서버와 Pod를 계속 관찰해 terminal 수용했으며 재반입하지 않았다.

제품·시험 소스 변경0·신규 시험0이다. 최종 runbook7파일 관련135/135,34.15초·exit0·실패/오류/건너뜀0·경고2다.
전체5,693건은1.28초 수집만이다. 첫 PYTHONPATH 누락은 수집 오류7/실행0/exit2이며 별도 보존한다.
선행 다른7파일124통과·23.43초와 실제 dry-run/반입/smoke를 최종 pytest 합계에 더하지 않는다.
SQL001..062/uv.lock63·동결45 SHA를 확인했고 보존35DB·실제 제품 DB에 접촉하지 않았다.
공개 증거의 artifact10 SHA·cleanup/전송/node receipt·JUnit을 대조했다. 요구268행·원본11hash·design3,135링크/
fence 균형·인계9문서/583링크·변경 공개 파일 비밀 부재와 diff를 검증했다. 새 design의 중국어 문자0과 남은
gputest PostgreSQL process0도 확인했다. 제품 소스가 그대로인 이번 문서 증분에서 정적 코드 gate는 재실행하지 않았다.

## 다음 필수 개발과 실제 시험

다음은 승인된 exact 제품 대상의 공식 자격/API CA·전체 client trust/custody 복구, 옛 자격 거절·새 TLS/
DB5역할·제품 복귀 수용이다. 승인 응답 없이 노출된 제품 자격을 사용하거나 회전하지 않는다.
복구 후 이번 image의 exact manifest·current UID/CAS rollout/readiness/멱등 재개를 수용한다.
완료한 반입을 반복하지 않는다. 별도 승인 후 영속 archive PVC·원문 witness·same-store 재시작·node-side ACK/
전체 사용자 source/currentness로 연결한다. O3 독립 allocation/fence/반환·같은 실행의 비영 usage/release·원장·
Credit, 지원 GPU 다중 노드 학습/추론, 같은 설치 P2와 P3 배포/장애/복구·고정 RC 전체 회귀는 남는다.
Unknown을 SQL/timeout/새 프로젝트로 우회하지 않는다. 첫 배포판과 기존 자격 사고 복구는 아직 미완료다.
