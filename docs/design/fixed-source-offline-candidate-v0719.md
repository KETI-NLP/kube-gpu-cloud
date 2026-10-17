# v0.719 — 동일 고정 소스의 offline 후보718·양 아키텍처 준비

제품 소스는 `5bdb28375728f9a0d23adef22404dd334d7c72f2` / schema062로 고정했다. 같은 소스를 읽는 전체 회귀77364를 재시작하거나 수정하지 않고 **미승격 LOCAL 준비만 병행**했다. [실제 빌드·독립 대조·원문](../evidence/fixed-source-offline-candidate-v0719-2026-10-17.json). 생산/TEST 변경0·신규 pytest 수집/실행/통과0이며 전체681파일21512건의 최종 수용은 대기 중이다. 문서만 별도 branch에 커밋하고 원래 reader 종료 전 main 통합·후보 승격은 하지 않는다.

## 완료한 준비와 독립 검증

고정된 기존 공식 템플릿·upstream1409·offline Go 캐시를 재사용해 ARM64/AMD64의 containerd/shim/frontend를 **각3개 실제 빌드**했다. 각 build/capsule 실제 exit0·ELF header/길이/SHA·pair manifest와 현재 native 입력38개를 대조했다. 변경 전 capsule을 relabel하지 않고 수정 client가 포함된 새 입력으로 준비했으며 ARM ELF 실행0이다.

각 새 v6 capsule의 파일45+manifest/regular46·payload756·잠금 의존31·현재 lock export·stage SHA를 별도 대조했다. dependency minimum glibc는 ARM2.27/AMD2.34다. AMD64 capsule의 공식 fresh offline 환경에서 wheel7/모듈7/import39/CLI27/의존31을 실행했고 개발 의존 bridge·실제 클러스터·managed DB 접근0이다. 선언한 `/var/lib` 설치 prefix는 manifest의 예정 경로이며 실제 host에 만들지 않았다.

새 CPU 후보 `gpu-platform-pilot-runtime:local-v0718`은 network-none/no-pull로 별도 빌드했다. 고정 source/version label·RO rootfs/비특권/no-network/host mount0에서 payload756/import39/CLI27/의존31/pip check를 확인했다. image config ID는 `sha256:4671f91154d7af249897e5d52d13f912810c9e41a794e57d6b8f9cb37aa4c2c6`이며 registry digest가 아니다. tar/gzip SHA·manifest/config를 검증했고 gzip130995000바이트로 기존 전송 상한 이내다. 이는 전송·실제 배포를 수행하거나 새 전송 권한을 얻었다는 뜻이 아니다.

독립 감사는 source1713/보존45·이전 참조362개·native6/capsule2/새 CPU 후보를 대조해 actual exit0이다. 기존 이미지9개와 이전 ARM/AMD capsule2개도 그대로 보존했다. CPU 이미지와 capsule의 별도 smoke를 서로 합산하거나 신규 pytest로 세지 않는다. 현재 source의 부분 전수·관련782통과·이전 소스21501통과를 최종 전수 통과로 가산하지 않는다.

## 미완료 조건과 다음 개발·시험

다음 **CI/P1-O3/R2:** 같은77364의 실제 종료와 worker8개·모든 실패/raw collection/JSONL/report/JUnit/source1713 전후SHA를 대조한다. 관측 timeout을 종료로 취급해 재시작하지 않는다. 전수 수용 이후 같은 source의 배포/설치자·현재 환경/권한/영향 및 남은 전달/core-hook 범위를 기존 승인·거절과 대조한다. 거절된 source/ELF 전달을 새 capsule 포장으로 우회하지 않는다.

이어 같은 build의 실제 user GPU·독립 allocation/end/fence·전체 inventory/host FD-VMA·S1/raw/archive/headACK/current·기존 중앙 비영 usage/release/원장/Credit·지원 다중노드/진척·ETA/중지/drain→동일 설치P2 offline/TLS/분리DB/migrate→owner bootstrap→check/API·CLI·worker/제한 자격/복구→P3 고정 지원 범위의 장애·upgrade·backup/restore/RPO·RTO/runbook/RC를 수용한다.

실제 제품은 마지막 image690/수용694이고 후보697은 철회다. 원격 전달·host 설치·runtime 기동·새 observer/hook/RBAC/node·운영DB/보존35DB·GPU·중앙 정산 효과0이다. SQL001..062/uv.lock/원본11/동결45·native/서명 원문/dump·oldGap/Unknown180과 과거 Finish/Begin 원인 미확정을 보존한다. 준비물·서명/ACK·Pod 종료를 allocation/fence/물리 반환 권위로 해석하지 않으며 첫 팀 사용 배포판은 미완료다.
