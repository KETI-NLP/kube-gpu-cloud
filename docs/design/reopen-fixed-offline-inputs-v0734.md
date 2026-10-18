# v0.734 — 재열기 보정 소스의 LOCAL 설치물·고정 전수 시작

2026-10-18 KST·생산 소스 c74f51a/schema062·main 기록443d691. [실제 빌드·로컬 검증·부분 전수 원문](../evidence/reopen-fixed-offline-inputs-v0734-2026-10-18.json). 개발 기록 v734와 이미지 release label v0.732는 구분한다. 실제 제품은 기존718이고 새 host 설치/rollout·사용자GPU/정산 수용은 아니다.

## 같은 소스의 새 산출물

추가 journal 재열기 보정으로 [앞선 b43a185 설치물](fixed-journal-offline-inputs.md)의 package payload1파일이 달라졌다. 이전 산출물을 relabel하지 않고 source1714·payload756·native Go38·upstream1409·readonly backend tool161·현재 lock export/의존31을 먼저 대조했다. `hatchling.build`로 wheel7개를 다시 빌드해 RECORD/metadata/의존/console entry27/payload 전체가 일치함을 검증했다. uv.lock·SQL001..062·원본11/보존45는 바꾸지 않았다.

whole native 입력에 payload SHA가 포함되므로 ARM64/AMD64 containerd/shim/frontend 각3개를 새로 빌드했다. ELF header/길이/SHA·pair 전체 입력·각 캡슐 regular45+manifest/46파일·최소 glibc ARM2.27/AMD2.34를 대조했다. 자기 빌드만 nice19/GOMAXPROCS2로 제한했고 네트워크/host 설정 변경0이다. 새 prefix `/var/lib/gpu-platform/runtime-pilot-72642e29c441ecba11b915e35ba73990`은 manifest의 예정 경로일 뿐 실제 host에는 만들지 않았다. ARM ELF 실행0이며 AMD의 fresh offline 환경은 wheel7/import39/CLI27/의존31·개발 bridge 없음으로 검증했다. 캡슐 전체 bytes/SHA는 봉인 원문에 있다.

새 CPU 이미지 `gpu-platform-pilot-runtime:local-v0732-reopen`의 config ID는 `sha256:740373085869f0a44db9e905946e3d66cceb00438ffb075fa933cf1cd9da86e9`다. **registry digest가 아니며** 기존 tag를 덮어쓰지 않았다. 이미지 조회 전부터 현재 Docker endpoint가 개발 호스트 Unix socket임을 검증했다. network-none/no-pull·원래 base20/새23layer·비-root10001:10001·RO rootfs/cap-drop ALL/no-new-privileges/host mount0에서 payload756/import39/CLI27/의존31/pip check를 실제 대조했다. tar/config/gzip 전후 SHA·gzip130991614바이트/기존134217728 상한을 확인했다. 기존11이미지·이전718/737 캡슐4개를 보존했고 독립 audit21514 actual exit0이다.

최초 system Python 실행은 제품 모듈 import 경로가 없어 출력/빌드 전에 실패했다. 이미 검증된 devsafe Python으로 실행한 preflight만 수용한다. 새 product 오류나 pytest 통과로 세지 않는다. 이번 생산/TEST 변경·새 pytest 사례0이며 관련353통과도 반복 실행/가산하지 않았다.

## 최신 전수는 진행 중, 이전 실패는 보존

main443d691/source1714를 고정해 새 도구 **10037**의 전체 회귀를 단회 시작했다. collection actual exit0·682파일21544수집이며 원래681파일의 각 shard/파일 순서는 보존했다. 새 journal9사례 파일만 full7의 기존 pilot-delete 다음에 넣었고 기존21525 ID 전체 유지/신규19=journal9+operator10이다. 기존 source-proven UUID4 display11 규칙만 사용하며 선택/결과를 바꾸지 않는다. `-vv`는 진단 가시성만 높인다.

봉인 checkpoint의8worker PID/부모/birth/원래 명령은 모두 실제 살아 있었고 **부분95 call/95 teardown/95 call 통과·관측 실패/skip0**였다. complete-line raw prefix와 source1714/보존45/clean HEAD를 대조했다. 이 숫자는 snapshot이지 최종21544통과가 아니다. 최초 checkpoint의 JUnit 인자 비교 오류는 별도 실패로 보존했고 수정된 읽기 전용 검사만 수용했다. worker 신호/ptrace/재시작·timeout/검사 완화0이다. 도구10037의 실제 종료 뒤 모든8exit·전체 raw/collection/순서/JUnit/source 전후SHA를 다시 대조해야 한다. 실행 중 main은 고정하고 이번 기록은 별도 작업트리에만 검토·커밋한다.

원래 source f6f698f/57080의21525실행/21524통과/실패1·exit1은 [별도 최종 감사](original-full-closure-v0733.md)대로 보존한다. 과거 전수·관련353·import/CLI smoke·부분95를 새 전수 수에 합산하지 않는다. 새 전수는 자격 없는 로컬 `/tmp` fixture만 사용하며 DB35·실제 cluster/GPU에는 접근하지 않는다.

## 다음 필수 개발·시험과 수용 경계

1. **CI:** 같은10037의 실제 최종 종료·모든 실패/phase/JUnit/source를 감사한다. 완료 writer/이전57080 재실행0이다. 최신 소스 전수 수용 전 실제 산출물 승격0이며 기존 제품718/설치·Unknown180/source196/oldGap을 보존한다.
2. **P1-O3/R2:** 지원580에서 해당 실행의 GSP·위임/공유·지연 경로까지 귀속과 성공/실패를 구분하는 적격 증거를 우선 확정한다. 이미 수용한 V6 전달/추가4hook/owner-loss를 반복하거나 census0/typed free 일부를 전체 inventory/allocation/end/fence/host FD-VMA 권위로 올리지 않는다. 그 증거를 같은 원래 사용자 source/S1/raw/archive/headACK/current·실제 사용자GPU/LWS·기존 중앙 비영 usage/release/원장/Credit·지원 다중노드 결과/진척·ETA/중지/drain에 연결한다. 새 실제 hook/권한은 기존 승인과 영향 범위를 먼저 대조한다.
3. 이어 **동일 설치P2**의 공식 offline/TLS/분리DB/migrate→owner bootstrap→check/API·CLI·worker/제한 자격·중지/정산/재시작 복구, **고정P3**의 장애/upgrade/민감 backup·restore/source revoke/RPO·RTO/runbook/RC를 수용한다. 이번 LOCAL smoke는 실제 P1/P2/P3 수용이 아니다.

닫힌 rollout v0.732는 이미 관련353에서 검증했으므로 새 allowlist 작업은 필요 없다. 이번 immutable tag suffix 때문에 임의 버전을 더 허용하지 않는다. API404·Pod 종료·관측 누락/합성 증거·서명/ACK·partial count로 물리 반환을 추정하거나 Unknown을 임의 SQL/timeout으로 해제하지 않는다. 새 회계기·기능 확대·지원 범위 축소 없이 첫 배포판 미완료를 유지한다.
