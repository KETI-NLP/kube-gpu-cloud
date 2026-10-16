# v0.698 — 통합 V6 offline 후보·ARM capsule LOCAL 준비

고정 source `e1bcd81b585f7ff27efbcaedcd7e63626f487b39` / candidate image697 / DB schema062. 개발698은 문서·증거만 변경한다. 실제 제품 source75d4796/image690·마지막 실제 수용v694와 구분한다. [검증 기록](../evidence/v6-offline-candidate-inputs-v0698-2026-10-17.json). 첫 배포판은 미완료다.

## 고정 소스와 실제 수행한 로컬 검증

v697의 exporter capture·5-port actor·서명 S1·128pin/RO 복구 소스1704 SHA를 고정했다. 같은 source의 관련3865 고유 항목 수집/실행/최종 통과·신규/확장75를 참조하며 이번 실행 수로 합산하지 않는다. 초기 TEST 문자열 보정 뒤 두 파일33개를 재검증해 대체한 경계도 유지한다. 이번 pytest 신규 수집/실행0·전체 프로젝트 수집/실행0이다.

검토된 readonly build 도구161 SHA와 기존 hatchling backend로 wheel7을 offline 빌드했다. source↔wheel↔실제 CPU 설치의 payload756, 필수 import39, CLI27, 잠금 의존31과 pip check를 대조했다. 기존 V5 설치물을 V6로 relabel하거나 덮어쓰지 않았다. 공개 ABI/ops preflight·양성 exporter-private 세대·V6 원래 복구 전체를 같은 후보로 묶었다.

개발 호스트의 Unix Docker endpoint와 고정 base350/기존6개 image ID를 먼저 확인했다. 새 `gpu-platform-pilot-runtime:local-v0697`만 network=none/pull=false로 빌드했다. uid10001:10001·cap-drop ALL·no-new-privileges·RO/no-host-mount CPU smoke에서 Python3.12.14·import39/CLI27/의존31·payload756을 확인했다. config-ID `sha256:1bdf47a50a51f2b108764629f7823705fb28adeeeb410cbecc4605a665bea205`는 registry manifest digest가 아니다. tar/gzip의 ref/config와 SHA를 대조했고 gzip 130990797byte는 기존134217728byte 상한 안이다. 기존350/657/675/680/684/690 ID는 전후 일치한다.

고정 upstream1409 SHA를 전후 대조해 ARM64 containerd/shim/frontend3개를 새 output에 offline cross-build했다. native38/전체 package756의 새 pair와 같은 wheel7·dependency31·원래 pause/uv를 capsule에 포함했다. 별도 `/tmp` stage에만 unpack해 모든 manifest 파일과 현재 payload, lock export와 dependency target을 대조했다. capsule SHA `f69c05157d6fe06fbd84f63283cf1fe42acac54992921f30e2f5ac6ecb7b67b8`, 예정 불변 prefix `/var/lib/gpu-platform/runtime-pilot-bf4b3985af6854b88273d8f96a8667ac`다. 그 prefix를 실행 host에 만들거나 ARM ELF를 실행하지 않았다. 자격·키 포함0이다.

## 실제 영향과 보존

새 로컬 Docker tag와 `/tmp` 산출물만 만들었다. 원격 source/진단 전달·실행 host 설치·클러스터·운영DB/보존35DB 접근·observer/source/key/epoch 회전·GPU·중앙 비영 정산은0이다. 이전에 요청한 데이터 전달의 답변이 없으며 자동 심사 거절을 우회/재시도하지 않았다. 로컬 준비 완료를 원격 배포나 실제 authority 수용으로 표현하지 않는다.

SQL001..062/uv.lock/원본11/동결45·native·signed raw/dump·도구161/upstream1409·이전6개 로컬 이미지와 기존 host prefix를 보존했다. v697 private 100개 SHA를 다시 확인했다. oldGap/Unknown180/예약/Credit/slot 쓰기0이다. V6 관측·균형 counter·서명·ACK는 전체 inventory/end/fence/물리 반환 권위가 아니며 기존 ALL/RM USER 및 부분 metadata 거절을 유지한다.

## 다음 개발·시험

다음 **P1-O3/R2:** 대기 중인 데이터 전달 범위를 해결한 뒤 같은 build의 exporter/peer 마지막 참조와 전역 core hook 영향을 검증하고, 준비된 공식 V6 image/39-module 새 불변 설치물을 같은 원래 capture에 연결한다. 설치만 반복하지 않는다. preexisting/pool/deferred/firmware·전체 inventory/독립 end/fence/host FD-VMA→같은 실제 user GPU/S1/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit→지원 다중노드/진척·ETA/중지·drain→같은P2 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한 OS/빌드 반복·과거 Gap/Unknown 소급 해제0이다.
