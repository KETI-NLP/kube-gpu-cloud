# v0.681 — V4 공식 offline 후보·ARM capsule LOCAL 준비

기준/후보 제품 소스 `cf9b2d3` / candidate image680 / schema062. 개발681은 검증 기록과 문서만 변경한다. 현재 실제 제품은675이며 마지막 실제 수용은v678이다. [검증 기록](../evidence/v4-offline-candidate-inputs-v0681-2026-10-17.json). 첫 배포판은 미완료다.

## 빌드와 실제 실행 수준

선언된 hatchling backend의 캐시161파일을 기존 공개 검증의 SHA와 대조한 뒤 네트워크 없이 제품 wheel7개를 빌드했다. 원래 소스1689 SHA와 uv.lock을 전후 보존했다. 새 V4 core import5개를 포함한 payload750은 source↔wheel↔설치 파일이 일치한다. 기존675의 payload745/import28을 새 결과로 재해석하지 않는다.

검토된 local-v0350 base를 같은 로컬 Unix Docker endpoint에서 다시 확인하고 새 `gpu-platform-pilot-runtime:local-v0680`만 network=none/pull=false로 빌드했다. source label은 고정`cf9b2d3`, uid10001:10001/비특권·cap-drop ALL/no-new-privileges/RO/no-host-mount CPU 검증에서 Python3.12.14·의존31·실제 import33·CLI27·pip check·payload750을 수용했다. base350과 기존657/675 ID·layer prefix는 보존했다. config-ID `sha256:db000a70e90e3c4ec4757563b839e4612744655ca50a7247e007a79cd8725eae`는 registry manifest digest가 아니다. tar와gzip ref/config·원문 SHA/크기를 대조했고 gzip은130911569byte로 기존134217728byte 상한 안이다. 이미지와 원문은 보존한다.

같은 원본 upstream1409 SHA를 전후 대조해 공식 overlay/whole frontend의 ARM64 containerd·shim·frontend3개를 offline 빌드했다. whole frontend는 native38개와 전체 package payload750을 고정하므로 과거745 native pair의 manifest만 바꿔 재사용하지 않았다. 잠금 export·ARM dependency31·uv binary/image·새 pair와 같은 wheel7을 공식 v6 capsule로 준비하고 별도 `/tmp` destination에만 unpack/검증했다. capsule SHA `d0f11397852d96aef559bf41753bcd5d0cd82c8a4b5997f656d4ba9ab91a4fed`, 새 불변 prefix `/var/lib/gpu-platform/runtime-pilot-8d259d77f419c1de62c6cdc056faaaf8`다. 이 prefix를 실제 host에 만들거나 기존 prefix를 덮어쓰지 않았다. ARM native 실행·호스트 설치·daemon/CNI 설정 변경0이다.

## 보존·시험과 수용 한계

이번 저장소 변경은 문서뿐이며 신규 pytest 수집/실행0·전체 수집/실행0이다. v680의 관련1151 수집/실행/통과·신규131 결과는 같은 runtime source1689 SHA가 유지됨을 확인해 참조하되 이번 새 실행으로 합산하지 않는다. 이번에 실제 수행한 것은 wheel7 빌드·AMD offline image/CPU import33/CLI27·ARM native3 cross-build·capsule 로컬 검증과 문서 검사다. 개발 venv bridge가 아닌 기존 잠금 dependency31을 사용한다. ARM fresh host 설치/실행·사용자 GPU·allocation/fence/물리 반환/정산·P2 전체·RC 수용은 아니다.

SQL001..062/uv.lock/원본11/동결45·원래 signed raw/민감 dump·v680 private85 SHA·빌드 도구161/upstream1409·기존 local 이미지350/657/675·host prefix/oldGap/Unknown180/Credit/예약/slot을 보존했다. 이번 cluster/원격host/운영DB/보존35DB 접촉·observer 설치·source 회전·GPU 실행·정산0이다. RM USER-only release 거절과 모든 whole-return/권한 경계는 유지한다. Secret/자격을 artifact에 넣거나 출력하지 않았다.

## 다음 개발·시험 — P1-O3/R2

검토된680 release literal을 기존 release-only CAS 설치자에 연결하고 fresh target/권한/영향을 같은 승인 범위와 대조해 공식 공급·import/CPU 기동·새 불변 ARM prefix import를 실제 수용한다. 그 뒤 지원 build의 원래 V4 attach/pin/owner 상실과 shared/exporter-peer/preexisting/pool/deferred/firmware 완전성·원래 end/fence/전체 host FD-VMA로 적격 반환 출처를 닫는다. 완료한 로컬 빌드·675 공급·OS/firmware를 반복하거나 개인 임시 driver·부분 graph로 우회하지 않는다.

이어서 같은 실제 user GPU/S1/raw/archive/headACK/current→기존 중앙 비영 정산·지원 다중노드 학습/추론·진척/ETA·중지/drain→동일 설치 P2 공식 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다.
