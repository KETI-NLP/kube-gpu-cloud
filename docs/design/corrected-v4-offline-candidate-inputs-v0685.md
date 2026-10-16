# v0.685 — 콜백 보정 V4 공식 후보·ARM capsule LOCAL 준비

고정 source `f42659a794324d0f935850837f24c228f6810995` / candidate image684 / schema062. 개발685는 기록과 문서만 변경한다. 실제 제품은 source `cf9b2d3` / image680이고 마지막 실제 제품 rollout은v682, ARM 설치는v683이다. v684의 실제 pin 선언 거절은 보존하며 이번 빌드를 실제 보정 수용으로 재해석하지 않는다. [검증 기록](../evidence/corrected-v4-offline-candidate-inputs-v0685-2026-10-17.json). 첫 배포판은 미완료다.

## 보정 소스와 완전 offline 설치물

v684 관련16파일의631 수집/실행/통과·신규6과 source1689 SHA를 고정했다. 검증된 도구161 SHA의 hatchling backend로 wheel7을 네트워크 없이 빌드했다. 콜백 수정 파일을 포함한 전체 payload750의 source↔wheel↔설치 일치를 확인했다. 이전750-payload와 개수는 같지만 내용 SHA가 다르므로 이전 image680/capsule을 보정본으로 relabel하지 않았다.

기존 로컬 Unix Docker endpoint와 검토된 base350을 확인하고 새 `gpu-platform-pilot-runtime:local-v0684`만 network=none/pull=false로 빌드했다. uid10001:10001·cap-drop ALL·no-new-privileges·RO/no-host-mount CPU 검증에서 Python3.12.14·import33/CLI27/의존31·pip check·payload750을 확인했다. config-ID `sha256:04245e85b21ec62957a69bd189d13d36e4a439c787dea0df2f5b1ee2125d3ab9`는 registry manifest digest가 아니다. tar/gzip의 원래 ref/config·SHA·크기를 대조했고 gzip은130937929byte로 기존134217728byte 상한 안이다. 기존350/657/675/680 이미지와 layer prefix를 보존했다.

원래 upstream1409 SHA를 전후 대조하고 공식 whole frontend의 ARM64 containerd/shim/frontend3개를 새 output에 offline cross-build했다. native38/전체 package750을 고정한 새 pair와 같은 wheel7·잠금 dependency31·기존 uv/원래 pause image로 공식 v6 capsule을 준비했다. 별도 `/tmp` destination에 unpack해 모든 manifest 파일·현재 payload·잠금 export와 dependency target을 검증했다. capsule SHA `60fe48c6ac9a9ffdf9459f393fb7a88e7b9539ea500cfaca1ecd50620715db16`, 새 불변 prefix `/var/lib/gpu-platform/runtime-pilot-a587fc9113537312ff7c8c47d4b909f2`다. 실제 host에 이 prefix를 만들거나 기존 설치를 덮어쓰지 않았다. ARM native 실행·daemon/CNI 변경0이다.

## 실제 시험·보존 경계

이번 새 pytest 수집/실행0·전체 프로젝트 수집/실행0이다. 같은 runtime source1689 SHA의 v684 관련631 수집/실행/통과·신규6·경고2를 참조하되 새 실행으로 합산하지 않는다. 이번에 실제 수행한 것은 wheel7·AMD offline image/RO CPU import33/CLI27·ARM native3 cross-build·capsule 로컬 검증과 문서 검사다. 개발 venv bridge를 제품 설치물에 넣지 않았다.

v684 private 196 SHA·SQL001..062/uv.lock/원본11/동결45·역사적 signed raw/native/dump·도구161/upstream1409·기존 이미지/설치 prefix·oldGap/Unknown180/Credit/예약/slot을 보존했다. 이번 cluster/원격host/운영DB/보존35DB 접촉·observer·source/key/epoch 회전·GPU 실행·정산0이다. ARM fresh host 설치/실행·보정 image의 실제 제품 기동·pin102/owner-loss·사용자 GPU/물리 반환/fence/비영 정산·P2 전체/P3/RC는 미수용이다. RM USER-only release 거절과 현재 권한/CAS/멱등성/불변 이력/원자 회계 경계는 유지한다.

## 다음 개발·시험

다음 **P1-O3/R2:** 보정 image684를 기존 release-only CAS 설치자에서 검토하고 같은 승인 범위의 fresh 권한/target 대조 후 공식 공급·import/CPU 기동·새 불변 ARM prefix 설치/import를 수용한다. 이어 실제 V4 선언/pin102/owner 상실·shared/exporter-peer/preexisting/pool/deferred/firmware 완전성·원래 end/fence/전체 host FD-VMA→같은 실제 user GPU/raw/archive/headACK/current→기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한 OS/펌웨어·구 capsule 재설치/덮어쓰기·개인 overlay·과거 Gap 소급0이다.
