# 최신 image의 실제 반입과 제품 배포 준비

2026-10-02 KST. 기준 `2dc58ef`, 개발 증분 v0.250, 제품 package/image v0.248, schema062다.
[증거](../evidence/release-pilot-current-image-v0250-2026-10-02.json)를 함께 읽는다. 기존 승인 범위의 TLS 반입,
독립 node ref/content, GPU0·hostPath0 CPU smoke와 임시 객체 정리를 실제 완료했다. 제품 rollout 도구는 준비했으나
실제 적용하지 않았다. preflight 요약에서 비밀이 도구 출력에 포함된 사고 때문에 자격 회전 전 rollout을 중단했다.
첫 배포판은 미완료다. 이번 실제 결과는 P1의 전체 사용자 관측·authority·GPU 정산 수용이 아니다.

## 실제 image 반입과 정리

03:44:19 UTC current owner/cluster/system·trial namespace/node UID·boot·Ready·pressure·cordon을 재검사했다.
기존 승인 helper의 UID/image와 workstation1 IP10.1.92.11, containerd 저장 경로의 가용82,574,868KiB를 확인했다.
신규 host observer나 권한을 추가하지 않았다. 개발 host10.1.92.1:18766과 실제 client10.1.92.11/32를 구분했다.
private fresh credential과 짧은 수명의 TLS certificate/bearer를 기존 공식 도구로 생성했다. dry-run4/4 뒤 같은
journal/head의 ConfigMap·Secret·NetworkPolicy·import Pod4개만 생성했다. import에는 승인된 containerd image 쓰기가 있다.

전송 gzip120,610,886bytes/SHA는 선행 공식 image의 artifact와 exact이며 기존128Mi 제한을 유지했다.
서버의 download1/내구 ACK와 Pod exit0/restart0을 확인했다. 서버 receipt만으로 client가 ACK 응답을 읽었다고
표시하지 않는다. 독립 helper의 read-only node ref/content 검증은 config ID
`sha256:57f868d8a3139ce24f0851344303f80dc218cb9c219ae13ad08e1806f6652b44`와 OCI index
`sha256:8b8ff5e3ec4454d1efea986323717f238f4b47ac05329f9bd96a5c187b439432`를 수용했다.
같은 image의 비특권 GPU0·hostPath0 smoke는03:48:27 UTC Succeeded/exit0/restart0이다.

import4개와 smoke1개를 stored UID·CAS head로 정리하고 공식 cleanup receipt를 저장했다. 접수 뒤 pending인 삭제는
같은 journal의 GET 부재 확인으로 마쳤으며 실제 응답 유실을 주입한 것으로 보고하지 않는다. lifecycle의
reconciled_after_response_loss 표시는 이 재개 경로의 분류다. 최종18766 listener0이고 node image는 보존했다.
source/key/outbox·DB PVC·Unknown은 삭제하지 않았다. 새 namespace나 PVC 생성은0이다.

## 기존 rollout 도구의 좁은 변경

[`update_release_pilot_runtime.py`](../../scripts/update_release_pilot_runtime.py)의 명시 허용 집합에 v0.248만 추가했다.
임의 버전을 허용하지 않으며 current owner/대상·UID/RV·모든4개 사전 검증·변이 사이 재검사·전체 spec SHA·
실제 readiness 조건을 유지한다. 같은 schema062에서 release/image만 바꾸며 archive 설정·DB/route/OIDC/TLS
자료는 보존한다. archive 설치나 승인 대기 PVC/API 설정 변경을 이 경로로 끼워 넣지 않는다.

private 비교 함수 이름을 `_private_non_release_material`로 명확히 했다. 공개
`non_release_material_sha256`은 canonical SHA 문자열만 반환하며 완료 receipt에 이를 넣는다. 최종 비교는
여전히 private 자료 전체의 동등성 검사다. 비밀 base64 값이나 decoded config를 공개 receipt로 반환하지 않는다.
신규15건은 v0.248 dry-run/실행·archive 보존, 응답 유실·멱등 재개, 마지막 대상 drift, 변이 사이 subject/boot/
namespace 변경, 미검토 버전의 외부 I/O 전 거절, 공개 SHA/비밀 불출력을 포함한다. 시험 readiness fixture는
합성이고 실제 제품 rollout 증거가 아니다. product wheel/package·SQL/schema·lock은 변경하지 않았다.

## 비밀 노출 사고와 회전 조건

03:54:58 UTC read-only preflight의 private 비교 객체를 SHA 문자열로 오인해 도구 출력에 포함한 orchestration
오류가 있었다. pilot DB 역할5개 DSN 비밀번호·API TLS 개인키·cursor secret은 노출로 취급한다. 값은 이 문서와
공개 증거·Git에 재기록하지 않는다. 해당 도구 출력이 삭제되거나 접근자가 없었다고 주장하지 않는다.
Rancher/kubeconfig token과 OIDC signing key가 이 출력에 포함됐다고 확대 해석하지 않는다.

저장본은 owner-private였다. 비밀 없는 hash-only receipt를 별도로 생성한 뒤 불필요한 private preflight 사본과
새 전송 bearer/server key·pilot token 파일4개만 정확한 path/owner/mode를 확인해 삭제했다. secure erasure를
주장하지 않는다. forensic journal/receipt·private 계획과 짧은 수명 전송 credential의 계획 사본은 보존했다.
보호된 node 원문/key/outbox나 제품 Secret을 삭제하지 않았다.

제품 rollout은 dry-run/apply 모두0이다. DB5개 역할·API TLS 개인키·cursor secret을 기존 pilot UID에서 회전하는
구체 범위를 사용자에게 요청했고 응답 대기다. API CA·OIDC/Rancher 자격은 요청한 회전 대상이 아니다. 회전 전
기존 비밀을 사용한 제품 배포/사용자 여정을 재개하지 않는다. 기존 archive storage/API 변경 승인도 별도로 대기다.

## 시험과 다음 필수 작업

안정화된 최종2개 변경 소스 SHA를 공개 증거에 고정했다. 최종12파일 관련283/283·31.29초·exit0,
실패/오류/건너뜀0·경고2이며 전체5,484건은 수집만1.43초다. 선행156/156·24/24·279/279와 중복 합산하지 않는다.
첫 socket 제한의145통과/11실패, 존재하지 않는 시험 파일의exit4/실행0, 빈 journal directory 미생성의 로컬 초기화
실패를 최종 성공과 구분한다. 초기 typing path 오타도 최종 결과와 분리한다. Ruff/format832·제품 mypy439·
변경 script mypy1은 통과했다. 보존35DB를 시작하거나 migrate하지 않았고 이번 실제 DB 접촉/회계 변경은0이다.

현재 소스에서 공식 exact image 검사도 새 receipt로 재실행해 같은 config ID의 wheel7/source/설치512·manifest·
dependency31·CLI25/pip check를 수용했다. network-none/read-only/host mount0의 로컬 검사이며 새 실제 rollout이나
archive 수용은 아니다. OpenAPI 재생성 diff0·NRI/PodResources proto current, 요구268/원본11hash/내부 링크3,065개·
fence 균형, 인계9문서/543링크, 동결45 SHA와 SQL001..062/uv.lock63파일 불변도 검증했다.

03:54:58 UTC preflight는 제품4개 v0.244/Available1·generation 일치와 DB PVC UID/Bound, archive 비활성이다.
이 과거 GET을 자격 회전 후 상태로 표시하지 않는다. Unknown 잔액은 이번에 DB 재조회하지 않았다.
다음은 승인된 범위의 **pilot 자격 회전·실패/부분 완료 재개 검증→current 대상 재검사→v0.248 same-schema
rollout·실제 readiness/비밀 보존·멱등 재실행**이다. storage/API 승인 뒤에는 전용 PVC owner/CAS와 raw16의
archive intent/verify·same-store API 재시작 readback을 검증한다. node-side ACK·전체 사용자 source/currentness,
독립 allocation/fence·같은 실행의 비영 정산·지원 GPU·P2/P3는 남는다. 새 source로 과거 Unknown을 소급 증명하지 않는다.
