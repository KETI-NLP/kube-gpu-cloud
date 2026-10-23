# VMA 지원 중앙 runtime의 실제 공급·CAS 수용

2026-10-23 KST · 기준 `6ca6747` · 제품 산출물 source `2398b1e` · v0.829 후속 · schema064.
[검증](../evidence/vma-central-runtime-rollout-2026-10-23.json) · [현재 상태](status.md).

후속: [자기 RM sysmem CPU VMA 생성·정리](owned-rm-user-mapping.md)의 제공자2모듈과 최종 관련734를 로컬 구현/검증했다. 두 모듈은 본 CPU/ARM888에 미설치이며 실제 mmap/S1 수용으로 소급하지 않는다. 다음은 정확한 ARM 공급과 원래 post-arm 새 file birth의 실제 검증이다.

## 완료 범위

[직전 CPU 후보](vma-loader-and-central-parser-candidate.md)를 다시 빌드하지 않고 같은 archive로
workstation1에 반입했다. 기존 공식 TLS 전송/import journal·현재 권한/UID/boot 검사·
ref/content 검증·no-hostPath CPU smoke·원래 UID 조건부 정리를 재사용했다.
이어서 완료 reader/runtime 공급 이력에서 파생한 공식 image-only CAS로 같은 pilot의
API/worker 4개를 전환하고 새 Pod/ReplicaSet/이미지·Ready/restart0를 수용했다.

실제 API의 설치된 parser에 `rm-native-task-vma-custody-1024`의 CHUNK/LINK_CHUNK mode와
VMA 상수가 존재하며 현재 제품 source SHA와 같다. 이는 UID를 확인한 product 컨테이너에서
별도 Python으로 설치 코드를 읽은 결과다. **실제 새 Raw HTTP 전송·S1/중앙 COMMIT·VMA/GPU
표본·물리 반환·정산·첫 배포판/RC 수용은 아니다.** 이전 합성 Scope/unarmed loader 증거도
이 결과로 실제 source 권위로 승격하지 않는다.

## 정확한 공급과 변경 범위

현재 제품 namespace는 `gpu-platform-pilot-release-v0580`, UID
`e34a1ccf-4afa-4200-ab54-66fa58582259`다. 승인된 workstation1의 UID
`cc37d04e-4cc6-4613-b278-7b1f5ee6bea2`/boot `b75565e4-29cf-4559-a17b-90371d0f177d`와
현재 subject/권한을 공식 경로에서 재검사했다. 개발 호스트의
`10.1.92.1:18766` TLS 전송은 workstation1 `10.1.92.11/32`에만 제한했다.

이미지 `gpu-platform-pilot-runtime:local-v0829-vma-2398b1e`의 config ID는
`sha256:9443c83beb80eadce394db98521ad827d7d9f96c7442d4ef00e6cc3b55ea3d76`다.
registry digest가 아니다. gzip132,145,979byte/SHA
`a61a235b59df3a75be986f6e99f0812d1dcdf8602434f946ff76863b7fe18ca0`,
tar314,876,928byte/SHA
`d73794475591133eac664f11846dd43c9bb776ae2c78524dd3654cbe24fb64af`의 같은 바이트다.
888개 package payload와 wheel7은 재사용했고 현재 source와 package 파일 SHA가 같다.
wheel/native/image 재빌드·push0이다.

import server dry-run4 → 원래 import Pod UID
`671dec9c-a6ce-4c1e-91c5-807604837cc0`의 exit0/restart0 → 현재 node ref/content 확인 →
같은 이미지의 비root·hostPath/GPU 요청 없는 CPU smoke를 수용했다.
원래 TLS server Popen의 exit0를 기다렸으며 다른 PID 조회로 종료를 추정하지 않았다.
임시 ConfigMap/Secret/NetworkPolicy/import Pod와 CPU smoke Pod **5개만 원래 UID로 정리**하고
독립 API 부재를 확인했다. 이미지·원문 journal/receipt와 재현용 manifest는 보존했다.
대체 UID나 기존 제품/PVC를 삭제하지 않았다.

반입 전후 core4 UID/spec/Ready가 같다. 이후 공식 runtime server dry-run5·
release metadata Secret1개와 core Deployment4개의 UID/RV CAS5를 수행했다.
첫 apply/첫 verify의 Ready=false를 보존한 채 같은 journal의 읽기 전용 verify에서 완료했다.
재CAS·강제 재시작0이며 완료 뒤 재조회에서도 같은 head·추가 CAS0이다.
reader Secret 새 생성·TokenRequest·활성화·source/key/epoch 변경0이다.
일반 rollout으로 공급 이력을 우회하지 않았다.

## 다음 작업에 사용할 현재 parent

기존 parent `/tmp/gp-runtime-link.IRMTHoZM/live-plan/plan.private.json`/32e2fe5c,
head8ca52004와 reader Secret UID `70a62758-8c36-4ed1-bf29-f3c83ef0675a`는 보존했다.
**새 현재 parent**는 다음과 같다.

- plan: `/tmp/gp-vma-rollout.xq4gjZOX/live-plan/plan.private.json`
- plan SHA: `0a63e6d2d1ecc9b0736fc3c933c0321beeb663c83abd361c50b2e286b14b5d21`
- 완료 head: `026a3f427e946042f12e016d02d60eaf66abdcb9d8ff87f18cdba0c4bf079e41`
- 실제 API Pod UID: `e3d56644-4398-4820-8805-253e7926dbc5`, container `product`
- 설치 parser SHA: `6cac894501ac4d2bfad22bde77fec626fb1d3519de248c36dca9817387c803be`

후속 Guard/reader generation/runtime 전환은 새 완료 parent를 지정한다.
옛 plan의 source/spec를 현재 것으로 편집하거나 옛 token을 재발급된 것으로 표시하지 않는다.
보존된 reader token은 만료 상태이며 image 갱신은 관측 reader 재발급/활성화가 아니다.

## 보존·실패·시험 경계

기존 pilot DB만 TLS verify-full·REPEATABLE READ READ ONLY로 전후 확인했다.
schema064의149객체 지문·역할5·명령 상태 수·DB Pod/container/restart0·PVC·공유 Secret의
비release digest가 **모두 동일**하다. OIDC도 원래 UID/spec/Ready1이 같아 core4와 합계5 Ready다.
기존 원장/Credit/Unknown/slot·DB 역할/마이그레이션·RBAC·host 서비스/driver/GPU 변경0,
보존35DB 접속/시작0·source365 자격/관측 반출0이다. 새 중앙 회계기나 SQL/API를 만들지 않았다.

고정 source4089의 관련 **15개 전체 TEST 파일 537수집/537실행/537통과**다.
공급/CAS/DB 분리/VMA API 8파일402건(1206phase·JUnit256.200초),
TLS/반입/ref-content/UID 정리/CPU smoke 7파일135건(405phase·54.946초)이며 서로 겹치지 않는다.
각 원래 pytest/driver exit0·source 전후 동일·실패/오류/skip0·각 경고2다.
로컬 DB 시험은 새 `/tmp` PostgreSQL fixture만 사용했고 fixture 디렉터리를 정리했다.
신규 TEST 함수/제품 코드 변경0·전체 프로젝트 수집/실행0·과거490/408 합산0이다.
최종 전체 회귀/RC는 아직 남아 있다.

실제 반입 Pod가 Running일 때의 첫 verifier 거절은 원본 그대로 보존했다.
동일 UID가 Succeeded가 된 뒤 새 반입 없이 검증했다. private 도구의 import 전 들여쓰기 오류
(외부 명령0)와 정리 프로세스 종료 전에 receipt를 읽은 실패(읽기 전용)도 보존하고
원래 정리 종료 뒤 독립 검사를 완료했다. 이를 제품 시험 실패나 성공으로 합산하지 않는다.

감사 `/tmp/gp-vma-rollout.xq4gjZOX/audit-result.json` SHA
`2c7cca52ea76a56219409c42a72ce2ffbd68e3193b9d47d96b94aeabc591cb01`에
private1004참조·원래 시험 phase/JUnit·실패/성공·공급 chain·전후 보존 비교를 결속했다.
cache 도구161·SQL001..064·uv.lock·원본11/동결45·옛 signed Raw/Gap을 보존한다.

## 다음 개발·시험

P1-O3/R2의 다음 미완료는 **원래 arm 이후 성공 file birth와 적격 RM mapping context에서
자기 VMA mmap 성공/실패·callback을 같은 native seal/Raw COMMIT에 연결하고,
원래 source/head/ACK·재전송/current를 실제 수용**하는 것이다.
Unix map-memory 공개 ABI·소유 정리 계약을 확인한 뒤 bounded 구현/실패·경쟁·재시작 시험을 묶는다.
기존 열린 FD의 뒤늦은 채택·단순 devctl mmap 실패·합성 source/fixture로 대신하지 않는다.
이번에 완료한 image 공급/loader/설치를 다음 작업으로 반복하지 않는다.

이어 독립 allocation/backing·GSP completion/end/fence·승인된 위험 분리 →
같은 실제 LWS/GPU 비영 중앙 usage/release·원장·Credit·지원 다중노드 →
P2 동일 설치 사용자 여정 → P3 공동 복구/동시·in-flight·최종 전수/runbook/RC다.
선택 UI/부가기능을 추가하지 않으며 **첫 배포판은 미완료**다.
