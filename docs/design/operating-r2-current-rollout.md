# 같은 R2 설치의 수정 중앙 이미지 실제 반영

2026-10-31 · 기준 `68de7424` / v0.829 후속 / schema066.
[검증](../evidence/operating-r2-current-rollout-2026-10-31.json) ·
[직전 독립 설치](operating-independent-r2-acceptance.md).

## 실제 변경과 보존

기존 **gpu-platform-pilot-release-v0829-r2 / UID d3729620-5208-4260-83f1-9a830a6b6174**에
직전 원문 저장소 경계 수정본을 반영했다. 새 namespace/DB/bootstrap/tenant/project를 만들지 않았다.
신규 권한·host CAP/path·node native 설치/FIRST/cache·GPU/source/원래 FD 변경도 없다.
933 payload의 차이는 서버4파일뿐이며 agent/contracts/evidence 등은 같다.

이미 검증한7wheel을 재사용해 같은933/`3ab4e174` 중앙 이미지를 offline 빌드했다.
공식 검증의 CLI27·복구 명령3·runtime import54·의존성31·payload933/pip check가 통과했고,
network=none·read-only rootfs/host mount0·base14 layer prefix와 기존126 tag를 보존했다.
공개124,658,256byte image만 기존 승인 TLS/시스템 namespace/workstation1 경로로 반입했다.
원래 import terminal0·containerd ref/content·CPU smoke exit0/restart0·자기 임시5UID 정리를 확인했다.

실제 image는 `gpu-platform-pilot-runtime:local-v0829-operating-3ab4e1747590`, config ID는
`sha256:b5739da9e953f448d6f566aa1dab3b32b5c4fe2c8b4723148e2c55f2d92177a1`이다.
이는 registry manifest digest가 아니다. 실제 local OCI import manifest는
`sha256:049031c450d507d7732f7e6d48d6b4dd46601c0eb71db79a2619ee08344ce83d`다.

`scripts/update_release_pilot_runtime.py`의 공식 dry-run/apply 각 exit0이다.
현재 subject/cluster/namespace/node UID·boot를 매 쓰기 전 확인하고 Secret1/Deployment4를
UID/resourceVersion CAS로 반영했다. Secret은 release manifest/config의 release 필드만,
Deployment는 image/marker만 바뀌었다. 원래4 Deployment UID·그 외 전체 spec을 보존했고
generation2/새4Pod Ready/restart0·init/sidecar의 정확한 config ID를 확인했다.
정산·물리 반환의 권위가 아닌 rollout receipt SHA는
`82f3fe2c4dffe063c3958af7dded159fff340e7c4126bb9e82dc439ef0484a33`이다.

DB Pod/두 PVC·volume/OIDC Deployment UID와 Ready를 보존했다.
Secret의 비 release 데이터 및 config·DB DSN/TLS/API 인증서·OIDC·cursor/archive/catalog/scope는
전후 동일했다. DB migration·자격 회전·새 Job 실행은 없었다.
기존 install Job/schema066/DB5역할 수용은 앞선 설치 이력이며 이번 새 실행 수로 세지 않는다.

새 API의 원래 rollout Pod UID를 고정해 실제 site-packages에서 수정4모듈 SHA와
새 release manifest `b58979f9d04919ae0d964ce2e4f5e1d3ddc2883745dc88b7c27c0b0bf84257c3`를 확인했다.
API에는 자기 `api.dsn`만 있다. 기존 CA/leaf/SNI·loopback TLS1.3 live/ready200 및
설치된 gpuctl 운영자/사용자 whoami 각 exit0을 확인하고 자기 tmpfs 자격을 제거했다.
Kubernetes 토큰을 Pod로 전달하지 않았다. 이 loopback 검사는 NRI의 새 API egress 수용이 아니다.

기존 v0829는 공식 CLI GET5회로 ExecutionUnknown rev6/ApiAbsent·예약 active·미반환 검증,
Unknown180/정산0·tenant exposure 차단과6 quota GPU2/2가 그대로임을 확인했다.
기존 원문·부분 source 키와 두 node/helper/boot/native 설치는 보존한다.
Pod 교체/Ready·ACK·서명·이 이미지 공급을 GPU/fence/정산 수용으로 해석하지 않는다.

## 발견한 시험 데이터 오류와 최신 회귀

최초6전체파일은 **356수집/실행·355통과/1실패**였다. 기존 Secret 업데이트 정상 fixture가
schema064를 사용해 현재066만 허용하는 도구의 `pilot config contract changed`에 거절됐다.
제품/설치 도구의 허용 기준은 그대로 두고 정상 fixture/단언을 현재 `SCHEMA_VERSION`에 맞췄다.
일치하는 구버전61..65·미래67조차 migration 없이 수용하지 않는 음성6건을 추가했다.
기존 identity/혼합 schema 거절과 DB/cursor/비 release 보존 단언은 유지한다.

최종6전체파일 소스/별도 기존3ab 설치본이 각각 **362수집/실행/통과**, 실패/오류/skip0,
같은4,676 SHA/JUnit·잔여 TMP PG0이다. Secret/Deployment CAS·응답 유실/재시작,
foreign 마지막 target의 쓰기 전 거절·현재 권한/boot/namespace 변경·비 release 값 경쟁,
DB 역할 projection·offline image 검증을 확인했다. Kubernetes 양성은 TEST다.
별도 실제 반입/rollout/TLS 결과와 시험 수를 합산하지 않는다.

최신 전체 **33,757은 수집만/전수 실행·통과0**이다. 기존33,751 ID 보존·신규6개다.
직전 전체33739의387실행/386통과/1경계실패는 이력이며 이번 전수 통과로 relabel하지 않는다.
초기355/1·host 검증용 packaging이 없는 순수 runtime interpreter 선택 오류도 보존했다.
후자는 실제 변경 전에 종료했고 기존 검증용 interpreter로 확인했다. 제품 의존성/권한은 늘리지 않았다.
Ruff/format1·diff 통과이며 제품 type 변경0이라 새 제품 mypy는 실행하지 않았다.

SQL001..066·uv.lock·원본11·동결45·보존35DB를 보존했다. 비공개 audit295참조 SHA는
`93e79d58cac3c354e7ae837a1080f2fc3e8b585889919e71b70d13795795345e`이며 직전488참조도 대조했다.
receipt/원래 journal/TEST 결과는 backup에 보존하고 비밀은 문서·커밋에 포함하지 않았다.

## 다음 필수 P1-O3/R2

완료한 수정본 공급/반입/rollout·node933 설치/FIRST/cache는 반복하지 않는다.
이 **같은 R2**의 gateway/사용자 scope·source/pin/자격 목적지를 연결하고,
실제 NRI/raw/headACK/current·유실/재전송/재시작·원래 실행/GPU/LWS/TLS·운영 종료/독립 심사·
기존 비영 원자 정산/다중노드를 수용한다. 그 같은 설치의 P2 공식 여정 → P3 배포/장애/복구/RC·최종 전수다.
기존 Unknown/빈 S1/닫힌 FD의 소급 채택·SQL/timeout 해제·새 기준 반복·선택 backing 연구 gate 추가는 없다.
첫 배포판 미완료·physical_backing_verified=false다.
