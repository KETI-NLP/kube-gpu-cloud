# v0.675 — V3 지연 의존성의 offline 설치 import closure

기준 `623cbb0` / 개발 v0.675 / schema062. [최종 증거](../evidence/release-generation-import-closure-v0675-2026-10-16.json).
실제 마지막 수용 제품 source7b63306/image657은 변경하지 않았다. 이번 실제 클러스터 조회/변경0이다.
첫 팀 배포판·실제 사용자 GPU/반환/fence/중앙 비영 정산·P2 동일 설치/RC는 미완료다.

## 설치 검증의 누락을 보완

[v674](original-generation-capture-recovery-v0674.md)는 V3 capture·원래 pin50·읽기 전용 세대
복구를 연결했다. 하지만 [기존 설치 probe15](release-runtime-import-closure-v0657.md)는
V3가 선택 시점에 import하는 의존성을 명시적으로 모두 검증하지 않았다. package/payload hash와
top-level import만으로 지연 provider가 정상 import된다고 단정하지 않는다.

기존 `release_install_probe.RUNTIME_MODULES/PROBE`에 아래13개만 추가했다. 임의 plugin,
CLI main, package 재귀 발견을 하지 않는다. 기존15개·CLI27/의존성·완전 payload/source/wheel/
Python/architecture·원본 uv.lock 검사는 그대로다. 이는 내부 설치 영수증이지 공용 API나 DB
schema 변경이 아니다. 이전 제품657의15개 영수증을28개 수용으로 재해석하지 않는다.

- 기존 target bytecode generator 1개.
- OS block/sizes/callers/RW-lock provider 4개.
- OS error program/trace 2개.
- generation program/trace 2개.
- retirement program/trace·shared retained-history 3개.
- evidence generation snapshot 계약 1개.

총28개의 실제 import 경로가 fresh site-packages의 정확한 파일인지 확인하고 bounded SHA를
같은 staged wheel의 단일 regular ZIP member와 대조한다. 누락/외부 shadow/의존 오류·중복/
symlink/변조·누락된 receipt/크기 초과를 거절하는 기존 검증기를 재사용한다. import 성공을
실행 권한·GPU/capture 준비·ALL/end/fence/물리 반환·중앙 정산으로 승격하지 않는다.
source/key/observer/회계기/SQL·기존 usage/release/원장/Credit 변경0이다.

## 실패·재시작·관련 회귀

신규92개는 닫힌28/추가13 집합1개, 각13개의 누락/의존 오류/외부 대체39개, 성공 뒤 파일 변경과
새 process 재검증13개, 각13개의 imported hash/중복/symlink wheel 거절39개다. fixture는 TEST
배포물이며 실제 host/GPU/kernel 긍정은 아니다. 새 process마다 실제 import를 수행해 과거
성공 cache를 다른 설치 bytes에 재사용하지 않는다. 삭제/변조는 새 /tmp TEST 자료만 대상이다.

관련8파일 **271 수집/271 실행/271 통과·신규92**·경고2·실패/오류/skip0·collection/JUnit exact·source1676 전후SHA 일치/기존1674 불변·전체 회귀0이다.
기존 설치/image/사용자 API·CLI/worker·pilot host/복구 여정7파일과 새 시험을 포함한다. DB는
새 /tmp PostgreSQL fixture만 사용했다. source1676 전후 전체 SHA·JUnit/수집 집합을 대조했고
이전 소스의 결과나 예비107pass를 최종271에 합산하지 않았다. 전체 프로젝트 회귀는 RC 고정 후다.

## 실제 wheel·새 venv와 후보 경계

캐시된 선언 hatchling backend/tool source hash를 전후 대조하고 다운로드 없이 제품 wheel7개를
빌드했다. 새 venv의 product7/import28/CLI27은 성공했다. third-party는 개발 dependency bridge라
완전 독립 wheelhouse/클러스터/ARM/GPU 수용은 아니다. 처음 bridge 명령에 project-root만 넣은
조합은 필수 wheelhouse 입력 누락으로 venv 생성 전 거절됐고, 올바른 bridge 조합을 별도로 검증했다.

고정 source8d66ad3의 새 offline AMD 후보675를 network=none/pull=false로 빌드하고 비특권/RO/no-host-mount CPU smoke에서 payload745·import28·CLI27/의존31을 검증했다. config-ID는 registry digest가 아니며 기존 base/657 이미지·원문을 보존했다.

후보 source commit `8d66ad34adb62baa51593a780ef11e45b2f4dcad`는 코드/시험/LOCAL 기록을 먼저 커밋한 고정점이다.
그 뒤 package/lock/Containerfile 변경0을 확인하고 검토된 local-v0350 base에서 새 local-v0675만
만들었다. 로컬 Unix Docker endpoint만 허용했고 원격 engine/실행 클러스터에는 연결하지 않았다.
Python3.12.14/uid10001:10001·cap-drop ALL/no-new-privileges/RO/no-host-mount/CPU 검사에서
source↔wheel↔설치 payload745·runtime import28·CLI27·의존31/pip check가 통과했다.
config ID `sha256:bb0fbb063662b4854695423ac0d4458c1eaa97ebcb96ceab6893208d4f23e7b9`는 registry manifest digest가 아니다.
원래 base ID와 기존657 tag/ID는 보존했다. 새 tar/gzip ref/config·크기/원문 SHA를 대조했고
artifact는 private /tmp에만 보관한다. 노드 import/제품 rollout/새 host observer·GPU/운영 DB 변경0이다.
이 amd64 CPU 설치 수용을 ARM host·사용자 LWS·전체 target 물리 반환·P2 동일 설치 수용으로 쓰지 않는다.

SQL001..062/uv.lock/원본11/동결45/과거 signed 원문·민감 dump/보존35DB를 보존했다.
Unknown180/Credit/예약/oldGap은 변경하지 않았다. 그 상태의 마지막 실제 조회는 v674 증거이며
이번 새 live 조회인 것처럼 표시하지 않는다. 정적 검사7개의 명령과 결과는 연결 증거에 기록한다.

다음 **P1-O3/R2:** 이 후보의 지원 ARM host import/공식 V3 실행 profile과 같은 설치 실제 사용자 GPU·원래 S1/current/end/fence/완전 host FD-VMA/raw/archive/headACK→기존 중앙 비영 정산을 수용한다. 제품657 재공급·컴포넌트 귀속 실험 반복·import 성공의 실행/반환 권위 승격·oldGap/Unknown 소급 해제0이다. 이어 다중노드 학습/추론·진척/ETA·중지/drain→같은 P2 공식 여정/복구→P3 장애/복구/runbook/RC·고정 source 전수다.
