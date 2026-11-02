# 중지 worker를 보존한 실제 중앙 이미지 정렬 수용

2026-11-02 · 기반 `f667c937` · v0.829 후속 / schema066.
[검증](../evidence/operating-central-diagnostics-acceptance-2026-11-02.json) ·
[중지 유지 구현](operating-paused-runtime-rollout.md).

## 실제 완료와 영향

같은 개발 전용 클러스터와 승인된 전송/import 범위를 사용했다. 추가 승인·GPU·클러스터를
요구하거나 설치/FIRST/source CAS/metadata 기동 시험을 다시 반복하지 않았다.
기존 보정7wheel로 중앙 이미지를 `--network=none/--pull=false` 빌드했다.
933파일 전체·CLI27·복구 help3·runtime 모듈54·의존31/pip check를 공식 검사했다.
기존 로컬 image 태그127개와 base ID/14 layer prefix를 보존했다.

새 ref는 `gpu-platform-pilot-runtime:local-v0829-operating-5dc8eb4f902a`,
config ID는 `sha256:94b19cd2f3e2fea1aa8da5c7d138a45e31ffade8ee84160b8bd2a9e500029196`다.
제품 payload SHA는 두 노드 설치와 같은
`5dc8eb4f902a52090ca2eaead01fc6aa6a8b6878b8a02c1c781670997b871c97`이다.
config ID를 registry manifest digest로 해석하지 않는다.

현재 사용자/namespace/node UID·boot와 기존 pilot 보존을 확인한 후 공식 server dry-run4개,
10.1.92.1:18766 TLS→workstation1 전송·containerd import·별도 RO helper의 ref/content 검증을
수용했다. 공개 gzip124,655,537바이트·tar295,327,232바이트의 SHA/왕복을 확인했다.
원래 TLS 서버 exit0·실제 no-hostPath CPU smoke exit0/restart0·원래5UID 정리를 완료했다.
Kubernetes 토큰은 개발 호스트에만 두고 Pod에는 단기 artifact 전송 자격만 전달했다.

제품 namespace `gpu-platform-pilot-release-v0829-r2`의 원래 설치 불변 이력에서
Secret1/Deployment4의 UID를 대조했다. 다섯 대상 server dry-run 뒤 기존 current/UID·RV CAS
갱신을 수용했다. Secret의 비-release 자료와 분리 DB 역할을 보존했다.
**API·일반 worker·scope-worker3개는 새 image Ready**, user-serving-worker는 새 설정에도0이다.
원래 API 등의 CPU Pod는 rollout으로 교체됐다. 무중단 서비스나 GPU 작업 성공을 주장하지 않는다.
별도 CLI 재실행은 추가 replace0이며 독립 readback도 같은4UID/spec/실행 image와 중지0을 확인했다.
중지 대상은 실행 image ID를 수용하지 않는다.

기존 gateway는0·catalog 실행 권한10개 부재·maintenance 가드2를 유지한다.
두 노드 source4는 revision3/현재 등록·직전 자격401×4·같은 키/원문/설치본을 확인했다.
새 source/CAS·키 회전·원문 upload/headACK는 이번 수행하지 않았다.
공식 GET4개는 같은 Unknown/예약 활성·Credit 보류180/청구0·각 GPU예약2를 확인했고,
원래92파일도 보존했다. 새 GPU/관측·물리 allocation/fence/반환·비영 정산 수용은0이다.
DB/PVC·RBAC·driver/reset/재부팅·기존 kubelet/native 경로 변경은 수행하지 않았다.

## 시험과 실패 구분

이번은 실제 배포 수용과 문서 증분이며 제품/script/TEST 추가 변경0이다.
`f667c937` 관련5전체파일 **356수집/356실행/356통과·신규32**의 코드 SHA가 그대로임을
확인했다. 별도 collect-only356/실행0·실패/오류/skip/중복/임시PG0·Ruff3/mypy1은 해당
구현 증분 결과다. 이를 재실행 수나 실제 GPU 권위로 가산하지 않는다. 현재 전수0이다.
이번 실제 응답 유실·worker crash 주입0이며 로컬 합성 경쟁/복구 시험과 구분한다.

초기 GET-only 보조기의 비공개 출력 경로를 한 단계 깊게 잡은 오류는 로컬 공개 코드 조회에서
실패했다. rollout/독립 readback은 이미 완료됐고 오류 시 API exec 이전이었다.
원래 증거를 덮어쓰거나 mutation을 재발행하지 않고 현재 상태 대조 뒤 GET-only 나머지를
정상 경로에서 완료했다. apply 요청 횟수 계측은 없고 재실행 replace0은 별도 계측 결과다.

비공개 audit168참조 SHA는
`b409212bf111f39ed1e50fd42f22c1f6aa7ff0fc726f2c6b80685c708fb202e1`이다.
이전 완료 audit14/351 체크포인트와 코드 불변을 대조하며 과거 대형 archive를 다시 읽지 않았다.
SQL001..066/uv.lock·원본11/동결45·보존35DB는 변경·기동/migrate하지 않았다.

## 다음 필수 작업

**P1-O3/R2 원래 native/인프라 제어 인계·실패/경쟁/재시작**이 다음이다.
완료한 중앙 image 정렬/import·노드 설치/FIRST/source CAS/metadata 수명은 반복 gate에서 제외한다.
같은 개발 GPU에서 적격 실제 GPU/LWS/NRI/raw/archive/headACK/current·유실/재전송과
독립 allocation/반환 심사·기존 중앙 비영 usage/release/원장/Credit/claim·다중노드를 연결한다.
중지된 gateway/user-worker는 그 정상 인계 절차에서만 재개한다.
이후 동일P2 공식 API/CLI/worker 여정→P3 배포·장애·복구/runbook·고정RC 전수다.
과거 Unknown 강제 해제·새 DB/physical 별칭 우회·새 회계·선택 기능 확대0·첫 배포판 미완료다.
