# 운영927 중앙 이미지의 실제 노드 반입·CPU 실행 수용

2026-10-30 · 기준 `046df29f` · v0.829 후속 / schema066 유지.
[검증](../evidence/operating-central-node-import-2026-10-30.json) ·
[직전 이미지 준비](operating-central-image-and-access.md).

## 완료한 실제 작업

준비한 같은927 이미지를 workstation1에 반입하고, 해당 이미지로 CPU 프로그램을 실행했다.
새 빌드·wheel 재생성·Spark 재설치·GPU 호출은 하지 않았다.
기존 pilot을 바꾸는 rollout이나 신규 중앙 설치 완료는 아니다.

현재 Rancher 인증 주체와 cluster/system/trial/product namespace UID,
workstation1 UID `cc37d04e-4cc6-4613-b278-7b1f5ee6bea2`·boot
`b75565e4-29cf-4559-a17b-90371d0f177d`·amd64·Ready/pressure/runtime/IP를 확인했다.
기존 승인과 같은 system/trial namespace, TLS `10.1.92.1:18766`,
수신 허용 `10.1.92.11/32`, 고정 toolkit digest, containerd 도구/소켓만 사용했다.
RBAC·노드/드라이버 설정·기존 서비스 변경이나 새로운 host 관측자는 없다.

공식 전송 자격 생성기·secure import renderer·dry-run·lifecycle journal·전송 서버·
독립 node import verifier·no-hostPath smoke 경로를 그대로 사용했다.
새 짧은 전송 bearer만 이번 임시 Secret에 넣었다.
Kubernetes 토큰은 개발 호스트0700 경로의0600 파일에만 두었고 Pod로 보내지 않았다.
원본 첨부 kubeconfig의 권한/내용을 변경하지 않았다.

서버 dry-run4개 뒤 원래 계획의 ConfigMap/전송 Secret/NetworkPolicy/import Pod를 생성했다.
각 CREATE/DELETE의 현재 권한·UID/boot·원래 head/CAS·내구 intent/result를 재검사했다.
한 번 시작한 TLS 서버의 원래 PID/start tick·420초 한도와 원래 Pod를 끝까지 추적했다.
서버 ACK는 내구 보관 뒤 발행됐고 서버는 exit0으로 종료했다.
원래 import Pod도 Succeeded·exit0·restart0·정확 완료 marker를 통과했다.

ACK receipt의 `client_received_ack_response_verified`와 `node_import_performed`는 여전히 false다.
이 값을 사후 바꾸지 않고, 별도 Pod 성공/로그와 기존 toolkit helper의 읽기 전용
`ctr images list/check`·전후 helper UID/이미지 대조로 반입을 검증했다.
helper는 workstation1의 `nvidia-container-toolkit-daemonset-rthgb`,
UID `96d9acc1-4813-4108-8875-46c7c01d40a1`이다.

고정 이미지 참조는 `gpu-platform-pilot-runtime:local-v0829-operating-41b8353f65ed`다.

| 구분 | 실제 값 |
| --- | --- |
| gzip SHA256 / 크기 | `765681d31f6f2ad64376a4aca7741c8558c59f9895c63581286078de6c7cee79` / 124,529,214바이트 |
| node OCI index digest | `sha256:77ebe1e6b843bfc94f2f824d41c507049ac5968ebf514ac67f74e6bea37117c3` |
| image config ID / CPU runtime imageID | `sha256:7fc9151732b52c6f7645a3c42508b005792f61b7154f233f2dd45b82066a1f6a` |

node manifest/index digest와 Docker config ID를 혼동하지 않는다.
trial의 별도 CPU smoke는 비루트10001·read-only·cap-drop ALL·hostPath/GPU/서비스계정토큰0·
60초 한도이며, 정확 이미지명/config ID·import marker·Succeeded/exit0/restart0을 검증했다.
실제 GPU/LWS·사용자 API/CLI/worker 여정·DB 수용 시험으로 세지 않는다.

## 정리·보존·실패 기록

이번에 만든 원래 UID만 공식 journal의 UID precondition DELETE로 정리했다.

- ConfigMap `1eb9b451-54f1-4564-be23-e6fbcfc826af`
- 전송 Secret `eb8da27f-5317-4e28-96ad-802cf7f09e03`
- NetworkPolicy `2b99ea29-0f80-48e9-9241-ecf7b59ad1ee`
- import Pod `575f4576-5acc-46e6-ad36-d58cc315597b`
- CPU smoke Pod `3173f8a5-8996-4997-a6db-670f799d3adc`

원래 두 journal을 read-only로 다시 열어 정리 receipt·5개 API 객체 부재와
불확실 CREATE/DELETE0을 대조했다. API 객체 부재를 물리 반환 권한으로 해석하지 않는다.
노드 이미지와 backup 전달본은 보존했고 image prune은 없다.
기존 API/worker4개의 UID·generation·이미지 배열·Ready1은 전후 동일하다.
API/scope/user-serving worker의 같은 이미지 sidecar도 그대로 보존했다.
기존 Secret/DB·source/키·Unknown/Credit에는 접근하거나 변경하지 않았다.
보존35DB 미기동·SQL001..066/lock/원본11/동결45를 대조했다.

실제 CREATE 전 로컬 실행 driver에서 세 준비 오류를 보존했다.
컨테이너1개 가정을 직전 metadata 배열과의 정확 대조로 바꿨고,
공개 권한의 첨부는 원본 변경 없이 owner-private 사본으로 사용했으며,
공식 lifecycle에 필요한 로컬0700 디렉터리를 먼저 생성했다.
이 과정에서 원격 CREATE 재발행·서버 재시작·제품 guard 완화는 없었다.
별도 netlink 진단의 sandbox 거절도 실제 수용 근거로 쓰지 않았다.

## 관련 회귀·수용 경계·다음

같은4539 SHA·관련7전체파일 **135수집/135실행/135통과**, 신규0·실패/오류/skip0·경고2다.
실제 cluster 자격을 제거한 새 `/tmp` fixture에서 전송 ACK 내구성/timeout,
같은 출력 경쟁, 불확실 CREATE 재발급 차단, 응답 유실/재시작,
권한/UID/boot 변경·교체 UID 정리 거절과 CPU terminal 수용을 시험했다.
TEST Kubernetes 양성과 위 별도 실제 pilot 증거를 구분한다.
pytest/runner exit0·새PG pidfile0이며 제품/script/TEST 변경은 없다.
전체32,469은 직전 수집 이력이다. 이번 전체 수집/전수 실행0·최신 전수 수용은 미완료다.

비공개 `.local/regression-evidence/operating-node-import-20261030/audit.json`의78참조를 대조했다.
SHA는 `71c794d1db2f6c32d40e49bfbcf4f9066f9d28a8f9d70ac45bef882bd47ac118`다.
실제 전달/Pod/정리와 고정 소스/JUnit·원래 receipt/journal·전후 metadata를 결속한다.
자격/원문은 출력·커밋하지 않는다.

**다음 필수 P1-O3/R2:** 반입한 같은 이미지를 사용해 기존 pilot/Unknown을 보존하는
현재066 공식 독립 신규 중앙 설치·TLS/분리 DB 역할·migrate→owner bootstrap→check를 진행한다.
이어서 같은 원래 runtime의 grant 전 source/policy/pin·실제 비영GPU/LWS·두 S1/raw/archive/
headACK/current·독립 심사·기존 원자 정산/정산 후 claim·지원 다중노드를 수용한다.
동일 설치 P2 사용자 여정·P3 복구/운영/RC·최종 고정 전수까지가 종료 조건이다.
완료한 이미지/반입/ARM 설치나 내부 backing 연구·반복 승인을 새 gate로 늘리지 않는다.
첫 배포판은 미완료다.
