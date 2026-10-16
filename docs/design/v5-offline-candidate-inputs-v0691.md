# v0.691 — 통합 V5 offline 후보·ARM capsule LOCAL 준비

고정 source `75d479645214ce0111da20e623266791772d7347` / candidate image690 / DB schema062. 개발691은 기록·문서만 변경한다. 실제 제품은 source `f42659a` / image684, 마지막 실제 수용은v688이다. [검증 기록](../evidence/v5-offline-candidate-inputs-v0691-2026-10-17.json). 첫 팀 사용 배포판은 미완료다.

## 고정 소스와 offline 설치물

v690의 원래 import→SGT→DMA·명시적 capture/pin/RO 복구 소스1697 SHA를 고정했다. 관련32파일1925 수집/실행/통과·신규175를 참조하며 이번 새 pytest 실행으로 합산하지 않는다. 직전 실행의 TEST-only 보정과 개별 source/JUnit 경계도 그대로 보존한다.

검토된 readonly build 도구161 SHA의 hatchling backend로 wheel7을 offline 빌드했다. 기존33 import를 보존한37개, CLI27개, 잠금 dependencies31과 전체 payload754를 source↔wheel↔실제 CPU 설치에서 대조했다. v689의 독립 SGT만 배포하지 않고 통합 V5 전체를 같은 후보로 묶었다. 기존750개 설치물을 새754개로 relabel하거나 덮어쓰지 않았다.

개발 호스트의 local Unix Docker endpoint와 고정 base350을 확인하고 새 `gpu-platform-pilot-runtime:local-v0690`만 network=none/pull=false로 빌드했다. uid10001:10001·cap-drop ALL·no-new-privileges·RO/no-host-mount CPU 검증에서 Python3.12.14·import37/CLI27/의존31·pip check·payload754를 확인했다. config-ID `sha256:0315320d10818ca3258ece9d98480418dd275ed5db0ea59a73636f1188419e1d`는 registry manifest digest가 아니다. tar/gzip ref/config·SHA를 대조했고 gzip 130950946byte는 기존134217728byte 상한 안이다. 기존350/657/675/680/684 image ID를 별도 GET-only로 재검증했다.

고정 upstream1409 SHA를 전후 대조해 전체 ARM64 containerd/shim/frontend3개를 새 output에 offline cross-build했다. native38/전체 package754의 pair와 같은 wheel7·잠금 dependency31·원래 pause/uv로 v6 capsule을 준비하고 별도 `/tmp` stage에만 unpack해 모든 manifest 파일과 현재 payload·잠금 export·dependency target을 검증했다. capsule SHA `31797480cc25d625027087ab054d07a55bb4f9b469014fdc7a34ecebe4228b4d`, 예정 불변 prefix `/var/lib/gpu-platform/runtime-pilot-ac11602c2c49d9248ec1edd114ab6047`다. 이 prefix를 실행 host에 만들거나 ARM ELF를 실행하지 않았다.

## 시험·실제 영향·보존 경계

이번 새 pytest 수집/실행0·전체 프로젝트 수집/실행0이다. 실제 실행한 것은 wheel7, AMD offline image/RO CPU 설치·CLI/import, ARM native3 cross-build, capsule LOCAL stage, artifact SHA·보존·문서 검증이다. 같은 source의 v690 관련1925 통과는 새 실행 수가 아니다. 개발 venv bridge를 제품 설치물에 포함하지 않았다.

SQL001..062/uv.lock/원본11/동결45·기존 signed raw/Gap/native/dump·도구161/upstream1409·이전5 local image와 기존 host prefix를 보존했다. 직전 v690 private67 SHA도 재검증했다. cluster/원격host/운영DB/보존35DB 접근·observer/source/key/epoch 회전·GPU·실제 ARM 실행·host 설치·배포·정산0이다. oldGap/Unknown180/예약/Credit/slot 쓰기0이다.

새 V5 metadata는 기존 physical producer의 추가 거절 검사일 뿐 ALL-driver/end/fence 권위를 대체하지 않는다. 실제 원래 V5의 kernel/115pin/owner 상실·전체 target·사용자 GPU·중앙 비영 정산·지원 다중노드·P2 전체/P3/RC는 미수용이다. 물리 반환을 Pod 종료·404·누락·균형 counter·합성 fixture로 추정하지 않는다.

## 다음 개발·시험

다음 **P1-O3/R2:** image690를 기존 release-only CAS 설치자에서 검토하고 fresh 동일 target/권한/영향을 기존 승인과 대조해 공식 공급·import·같은 설치 CPU 기동·새 불변 ARM prefix import를 수용한다. 이어 원래 actual V5/pin115/owner 상실·DMA 입력 출처·exporter-peer/preexisting/pool/deferred/firmware·원래 current/end/fence/전체 host FD-VMA를 적격화한다. 같은 실제 user GPU/raw/archive/headACK/기존 중앙 비영 정산·지원 다중노드/진척·ETA/중지·drain→같은P2 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한 OS/독립 SGT 재포장·구 prefix 덮어쓰기·과거 Gap 소급0이다.
