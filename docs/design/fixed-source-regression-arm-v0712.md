# v0.712 — 고정 source 전수 종료·동일 ARM offline 준비

제품 source `4e970bb43c47bae9fd7e4f7ba4133ba49865a950` / schema062다. 개발712는 문서·증거만 변경한다. [실제 종료·원문 대조·ARM 산출물 증거](../evidence/fixed-source-regression-arm-v0712-2026-10-17.json). 실제 제품690/source75d4796·마지막 실제 수용694·후보697 철회와 구분하며 첫 배포판은 미완료다.

## 전체 회귀의 실제 종료와 독립 대조

같은 원래 coordinator44636이 **실제 exit0**으로 종료했다. 681파일 **21492 수집/21492 call 실행/21492 종료/21492 통과·실패0/오류0/skip0**다. 8개 worker도 모두 실제 exit0이다. 종료된44636은 다시 poll/재시작하지 않는다. 관측 만료나 긴 V4 시험을 중단·attach·재시작하지 않았으며 main HEAD/깨끗한 상태·source1712를 끝까지 고정했다.

별도 종료 감사는 실제 coordinator exit를 입력받아 원래 수집 stdout/목록·8개 raw JSONL/report/JUnit의 ID·각 setup/call/teardown·결과를 대조했다. 파일 중복/누락0·원래680파일 묶음 순서 보존·신규 Finish-loss 파일/2건만 추가한681파일 전체 집합 일치다. TEST UUID 표시 신원11개의 기존 canonicalizer만 집합 대조에 재사용했고 원문/JUnit·결과를 바꾸지 않았다. source1712 전후SHA·보존45·SQL001..062/uv.lock/원본11을 보존했다.

v709 관련 Python187·Go654/별도race654·과거 전수·단독/진단 통과는 이번21492건에 가산하지 않는다. 긴 V4 시험의 실제 종료는 LOCAL 계약 증거이며 실제 GPU/성능 보장이 아니다. 역사적 CRI line194 실패 원인은 여전히 미확정이다. 현재 고정 소스 전수 통과로 과거 실패를 삭제하거나 원인을 소급 특정하지 않는다. 원문 경고도 보존한다.

## 동일 소스 offline ARM build와 capsule

전수 실제 종료·독립 대조 통과 후에만 준비된 기존 공식 overlay/build/capsule 절차를 실행했다. 기존 공개 증거로 SHA가 고정된 템플릿2개를 재사용하고 새 `/tmp/gp712-arm-ready.fvS7gsku`에만 산출물을 생성했다. upstream1409 SHA를 전후 대조하고 offline Go/readonly modfile·기존 도구로 ARM64 containerd/shim/frontend **3개를 실제 빌드**했다. ELF header/길이/SHA·pair manifest·native 입력38개가 현재 소스와 일치한다. ARM ELF를 실행하지 않았다.

새 wheel7·잠금 의존31·현재 package payload756·원래 pause/uv/config를 v6 capsule에 묶었다. capsule138209280바이트·SHA `aa25b13765207d134b0953a25f4094daf8f188c31d29f8165d300de83a8efbd4`다. 별도 로컬 stage에서 manifest+파일45개(총 regular46개)의 SHA·전체 payload756·현재 lock export·ARM dependency target/minimum glibc2.27을 확인했다. 예정 prefix `/var/lib/gpu-platform/runtime-pilot-82264f3a8039fea0956e519055a0290d`를 실제 host에 만들지 않았다. 자격/키 포함0이다.

[v711 CPU 이미지 준비](fixed-source-cpu-staging-v0711.md)의 source4e970bb/wheel7·설치756·import39/CLI27/의존31/pip check·기존 이미지7개 보존도 같은 source다. 710/711의 대기 플래그는 당시 상태이며 이번 전수 종료 기록이 최신이다. CPU/ARM 준비는 아직 후보의 실제 host 설치·사용자 여정이나 GPU/authority 수용이 아니다. 이번 문서 증분의 신규 pytest case0이며 검토·커밋 뒤 main에 정상 fast-forward 통합한다. 문서 commit과 검증한 제품 source commit을 구분한다.

## 보존 경계와 다음 개발·시험

원격 전송·node import·실행 host 설치·클러스터 rollout·운영DB/보존35DB·새 관측/source/key/epoch·GPU·중앙 비영 정산 효과0이다. 과거 거절된 전달을 다른 포장으로 우회하지 않았다. native/서명 원문/dump·도구·기존 이미지·oldGap/Unknown180은 보존했다. 현재 권한/CAS/멱등성/불변 이력·기존 중앙 usage/release·원장·Credit·원자 회계/감사 불변이다. 전수·CPU·cross-build·서명/ACK를 allocation/fence/물리 반환 권위로 쓰지 않는다.

다음 **P1-O3/R2:** 같은 build의 공식 offline 배포물/설치자와 현재 환경·권한·영향 범위를 검토한다. 해결되지 않은 데이터 전달/원래 exporter-peer/core hook 범위를 기존 승인·거절과 대조하고 우회하지 않는다. 같은 실제 user GPU/독립 allocation·end·fence/전체 inventory/host FD-VMA/S1/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit 정산·지원 다중노드/진척·ETA/중지/drain→동일 설치P2 공식 API/CLI/worker/access/복구 여정→P3 지원 범위·장애/backup·restore/RPO·RTO/runbook/RC가 남는다. OS/기존 설치 반복·기능 확장·Unknown 소급 해제는 하지 않는다.
