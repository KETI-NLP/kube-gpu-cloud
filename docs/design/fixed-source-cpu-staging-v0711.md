# v0.711 — 같은 고정 소스 LOCAL CPU 이미지 준비

제품 source는 `4e970bb43c47bae9fd7e4f7ba4133ba49865a950` / schema062다. 개발711은 문서 기록만 변경한다. [실제 빌드·CPU 검증 원문](../evidence/fixed-source-cpu-staging-v0711-2026-10-17.json). `gpu-platform-pilot-runtime:staging-v0711`은 **미승격 로컬 준비물**이다. 실제 제품690/수용694·후보697 철회는 불변이다.

## 범위와 순서 조정

같은 전체 회귀44636은 main HEAD/source1712·원래 순서를 고정한 채 계속 실행한다. 이전710에서 전수 수용 뒤로 안내한 작업 중 독립 LOCAL CPU 이미지/패키징 검증만 병행했다. 전수 최종 수용·공식 후보 승격·ARM native/capsule·실제 설치/배포 조건은 바꾸지 않는다. 전수 실패 시 준비물도 승격하지 않는다. 소스가 바뀌면 같은 산출물을 최신이라고 표시하지 않는다.

기존 공개 증거로 SHA가 고정된 이미지 절차와 원래 `deploy/pilot-runtime/Containerfile`, 공식 manifest/`scripts/verify_release_install.py`를 재사용했다. 새 installer·의존성·회계기0이다. 개발 호스트의 로컬 Unix Docker만 사용하고 base0350의 exact config ID/layer prefix를 확인했다. `--network=none --pull=false`로 새 staging 태그 하나만 빌드했다. 기존0350/0657/0675/0680/0684/0690/0697 이미지7개 config ID를 전후 대조했다. 철회된697을 relabel하거나 재배포하지 않았다.

## 실제 LOCAL 결과

빌드·공식 CPU smoke·export는 실제 exit0으로 종료했다. 새 wheel7 설치 이미지의 source↔wheel↔설치본 **756개 파일 SHA**, 필수 **import39·CLI27 실행·잠금 의존31**과 `pip check`를 확인했다. Python3.12.14/amd64·uid/gid10001이며 network none·read-only rootfs·cap-drop ALL·no-new-privileges·host mount0이다. CLI `--help`는 실제 사용자 실행/DB 여정이 아니다.

config ID는 `sha256:8449bcff4fd10005a755c4fc2f7a2e3125e272ec67b50658174fb2a7401faa48`이며 registry manifest digest가 아니다. tar311776768바이트/gzip130992161바이트를0600으로 보존했다. 압축 상한134217728바이트와 tar manifest/tag/config SHA·압축 해제 SHA를 대조했다. 기존 `InvalidDefaultArgInFrom` 경고1개도 보존했다. base ARG 기본값은 없지만 실제 명령은 검토된 값을 명시했고 빌드는 exit0이다. 관련 없는 Containerfile 보정은 추가하지 않았다.

source1712 SHA·생산/TEST 구현·uv.lock은 불변이다. 신규 pytest 수집/실행/통과0이다. 관련187·native654/race654·부분 전수·과거 설치 성공을 이번 전수 통과에 가산하지 않는다. 전체681파일21492건의 최종 종료·실패·원문 대조는 대기 중이다. 기록은 별도 작업트리에서 검토/커밋하며 전수가 실제 종료하기 전 main에 통합하지 않는다.

## 미완료와 다음 개발·시험

이번 준비의 원격 전송·node import·실행 host 설치·클러스터·운영DB/보존35DB·GPU·중앙 회계 효과0이다. 과거 거절된 전달을 우회하지 않는다. SQL001..062/uv.lock·원본11/보존45·native/서명 원문/dump·oldGap/Unknown180과 현재 권한·CAS·멱등성·불변 이력·원자 회계/감사를 보존한다. CPU 성공을 allocation/fence/물리 반환으로 해석하지 않는다.

다음 **CI/P1-O3:** 같은44636 실제 종료·모든 실패/raw collection/report/JUnit/source SHA 대조→동일 source 수용 시 새 공식 후보/native/ARM capsule·설치자 검증이다. 이어 동일 실제 user GPU/독립 allocation·end·fence/전체 inventory/host FD-VMA/S1/raw/archive/headACK/current·기존 중앙 비영 usage/원장/Credit·지원 다중노드/진척·ETA/중지/drain→동일 설치P2 공식 사용자 여정→P3 장애/backup·restore/RPO·RTO/runbook/RC다. 원래 CRI line194 원인 미확정·첫 배포판 미완료를 유지한다.
