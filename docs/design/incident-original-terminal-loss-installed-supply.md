# 종료 응답 유실 경로의 실제 공급과 같은 사고 참조 보존

2026-11-08 · 제품 코드 `8b005b68` · node payload987 / 중앙8b005b68 / gateway3e2de0ec / schema068.
[현재 상태](status.md) · [계약과 소스 시험](incident-original-terminal-loss.md) ·
[실제 공급 검증](../evidence/incident-original-terminal-loss-installed-supply-2026-11-08.json).
첫 배포판은 미완료다. 실제 공급과 참조 보존을 수용했으며 사고 종결·정상 사용자 GPU·비영 정산 수용이 아니다.

## 오프라인 설치본과 시험

깨끗한 `8b005b68`에서 제품 wheel7개·기존 의존 wheel31개를 offline 조립했다.
원래 고정 build pin161과 native upstream1409파일을 보존했고 amd64/arm64 각각 native3개를 전체 payload987에 결속했다.
기존 image·의존성·uv·파일 모드를 유지한 아키텍처별45자료와 공개 전달물9개를 대조했다.
자격·키·DB 자료는 전달물에 포함하지 않았다. 네트워크 다운로드는 없다.

설치 wheel만 import한 관련14전체파일은 **369수집/369실행/369통과**·실패/오류/skip/중복0·경고2·786.52초다.
987 SHA와 제품7package import 위치, 수집 ID/JUnit 집합 일치, 고정 소스와 새 `/tmp` PG 종료를 확인했다.
제품 source bridge와 보존35DB 기동은 없다. 신규 시험0이며 직전 소스369/신규48과 합산하지 않는다.
전체 저장소 회귀는 아직이다.

## 두 노드의 새 비활성 경로

새 경로는 `/var/lib/gpu-platform/runtime-pilot-67e6b3277a9562d6ef0fe687a781bb75`다.
기존 승인 system namespace·hostPID/CAP/AppArmor·RO host root/RW platform parent 조건을 그대로 사용했다.
각 노드987파일·45자료·entrypoint27개와 최초 실행용29 layout·빈 native root·미사용 native journal seed2·CNI6만 준비했다.
이는 원래 source/key/epoch 회전이나 원래 native FD 소유권 생성이 아니다. GPU/BPF/CNI/daemon 실행은0이다.
새 설치 Pod/NetworkPolicy4개는 원래 UID/RV 조건으로 정리했고 system quota 사용량0을 확인했다.
원래 Failed holder2개는 UID/spec 그대로 보존했다. 종료 상태를 원래 kernel/cgroup 종료나 반환 증거로 삼지 않았다.

독립 readback에서 새987/45·제품 import7개씩과 빈 native root를 확인했다.
기존 a9bb9961의986/45, source119와 이번 원래 S1 합계24,576바이트·원래 root pin/빈 상태도 보존됐다.
기존 서비스·driver·노드 설정·RBAC·source 등록은 바꾸지 않았다. 실제 S1 retirement marker/불변 봉인은 아직 이 사고에 적용하지 않았다.

## 중앙 이미지와 같은 설치 CAS

기존 로컬 base14layer와149태그를 보존해 `--network=none --pull=false`로 새 이미지를 빌드했다.
ref는 `gpu-platform-pilot-runtime:local-v0829-terminal-loss-67e6b3277a95`, config ID는
`sha256:f4005f7c46327377e00556e0e982f467c0870728a0e92b937cb446da884bf3d2`다. registry manifest digest가 아니다.
승인된 TLS `10.1.92.1:18766`→workstation1 경로에서 실제 ACK/원래 서버 종료와 containerd ref/content를 검증했다.
GPU·hostPath 없는 CPU smoke는 Succeeded/exit0/restart0이며 자체 import4객체·smoke1개를 UID 조건으로 정리했다.
공개 `/tmp` 조립물만 제거했고 복구 가능한 원래/새 배포 tar9개와 native 산출물은 backup에 보존했다.

기존 공식 `update_release_pilot_runtime.py`의 서버 dry-run→UID/RV CAS로 같은 중앙 Secret release 필드와 Deployment4개를 갱신했다.
Deployment/Secret UID·TLS/OIDC/기타 자격·분리 DB 역할은 보존했다. API·일반 worker·scope worker3개는 새 이미지로 Ready/restart0,
사용자 worker는 replicas0을 유지한다. schema068 그대로여서 migrate/bootstrap을 재실행하지 않았다.
gateway2와 그 원래 binding은3e2de0ec 그대로다. 이 부분 공급을 같은 cohort의 P2 전체 수용으로 표시하지 않는다.
공식 설치 CLI 조회 뒤의 gp_api/verify-full/REPEATABLE READ READ ONLY35테이블은 c9fd 접수 후 cut과 같았다.

## 실제 mixed custody와 멱등 재생

같은 deployment `970e48c7-ee25-45c0-a8e7-b241b3692145`, group `cafe3acd-2b02-4379-8fbd-0c9b6d9437d6`,
attempt `07b380e8-387a-44ea-a793-d53f7ce99604`, incident `c9fd7a63-7444-4786-b14c-c8feb4c59005`만 처리했다.
새 사고·project·tenant·장치 별칭을 만들거나 과거 종결 사건을 다시 열지 않았다.

새 설치의 공식 `gpuctl serving incident-custody-retain`을 현재 revision6과 원래 요청/계획 SHA에 결속했다.
Spark는 원래 holder UID/spec/container ID와 Ready actor cgroup을 대조하고 **OriginalTerminalLost**로 기록했다.
transport exit0/Failed·DeadlineExceeded는 원래 종료가 아니다. workstation1은 이전에 실제 수신한 원래 종료 row/exit0를 그대로 보존했다.
W1 원래 파일 SHA를 남기고 동일 row를 기존 계약의 node-keyed canonical envelope에 담았으며, 새 종료 사실이나 flag를 만들지 않았다.
실제 영수증은 `e530a2c6-5928-46d0-a20a-2f85f5c92829`, custody SHA는
`af56fed4e70fdbbdc319784b558e9b823c076044ab529dd5775a2ad389834d7c`다.
같은 body/key의 별도 CLI 재생과 공식 readback은 같은 영수증을 반환했다.
현재 source 입력은 W1 기존 v1·Spark 유실 전용 profile 두 개로 구별되고 `probe_current=false`다.

참조 POST/재생 뒤 선택35테이블에서 불변 event·audit·idempotency에 각1행만 추가됐고 다른32테이블과 모든 기존 행은 같았다.
영수증은 historical-reference-only, artifact-bytes-verified=false이며 반환/회계 권한은 없다.
이번 GPU예약2/Credit1,020μC Unknown·영구 attempt retirement·현재 node 격리는 유지된다.
이 사고의 실제 S1 차단/불변 봉인·자기 context 검증·중앙 최종 결정과 정상 GPU/비영 정산은 아직이다.
계정 분리는 독립된 사람의 심사가 아니다.

## 준비 오류·보호 자료·다음

초기 개인 사전검사의 source 파일 집계가 재귀 목록을 평면 목록으로 비교해 설치 전에 거절됐다.
기존119 해시를 그대로 요구하는 재귀 비교로 보정해 통과했다. 또 원래 capture의 operations **정수 집계0**를
직접 journal의 dict로 잘못 비교해 custody API 의도 전에 중단됐다. 원래 파일/envelope와 실패 기록을 보존하고 실제 형식으로 보정했다.
제품 검사·실제 차단 조건은 완화하지 않았다. 완료·불명확 host/API 작업을 이러한 기록 오류 때문에 재전송하지 않았다.

SQL001..068·uv.lock·원본11·동결45·내구92·보존35DB 비기동, 원래 실패/접수/원복 audit를 대조했다.
실제/설치본 감사5,906참조 SHA는 `52640826855cd8c0c927241209bc981fe1ad58c9e171be3ef240645109ac9996`이다.
다음은 **이 같은 custody/S1의 실제 신규 FIRST 차단·불변 봉인→기존 source의 현재 자기 context/4기록→기존 별도 계정의 원자 사고 결정**이다.
이어 kubelet 재시작 독립 제어 수명은 로컬 실패/경쟁/재시작과 실제 GPU 없는 시험으로 수용한다.
그 전 새 사용자 GPU를 실행하지 않는다. 그 뒤 정상 GPU·독립 raw/headACK·양의 종료/차단·비영 정산 P1→지원 P1→같은 설치 P2→P3/RC·비영 복원·전체 회귀다.
