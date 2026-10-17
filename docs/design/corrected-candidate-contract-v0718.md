# v0.718 — 보정 후보와 닫힌 설치자 계약을 먼저 고정

기준 `33e329d` / pidfd 보정 구현 `b337ea0` / schema062다. 같은 후보718의 공식 설치자 버전 계약을 먼저 묶어, native/배포물 준비 후 버전 literal만 추가해 전수를 다시 해야 하는 반복을 줄인다. 제품은 실제 image690/마지막 수용694이며 후보697은 철회·712는 이전 native 입력의 LOCAL 준비물이다. 후보718 이미지/native capsule은 아직 빌드·승격·실제 설치하지 않았다.

## 최소 변경과 안전 경계

생산 변경은 기존 `scripts/update_release_pilot_runtime.py`의 닫힌 allowlist에 **정확한 `v0.718` 한 literal 추가**뿐이다. 임의 최신/범위 선택·새 installer·권위·회계기는 없다. 동일 subject/cluster/namespace/node UID·boot/Ready 재검사, Secret/Deployment CAS·멱등 재시작·응답 유실, non-release 자격/DSN/archive 보존과 불변 영수증은 그대로다. fixture의 Ready/합성 권한을 실제 배포나 allocation/fence 증거로 쓰지 않는다.

기존 parameterized TEST에 새10조건만 추가했다. 양성7건은 응답 유실/재시작1·same-schema dry-run/apply2·쓰기 전 foreign 마지막 target1·쓰기 사이 subject/boot/namespace 상실3이다. 인접717/719·개행718은 외부 I/O 전에 거절하는 음성3건이다. **변경 전10수집/call/종료·3통과/7실패→후10통과**이며 이전 조건·기대값·timeout은 변경하지 않았다.

## 최종 검증 수준

최종 관련19파일은 같은 고정 source에서 **782수집/782 call/782종료/782통과·실패/오류/skip0·actual exit0**으로 끝났다. collection/raw JSONL/report/JUnit ID·각 phase와 source1713 전후SHA를 대조했다. [실제 시험·정적 검사·offline 사전 대조 원문](../evidence/corrected-candidate-contract-v0718-2026-10-17.json). red/green10과 과거/진단 통과를782에 더하지 않는다.

offline 사전 대조에서 upstream1409·기존 template2·wheel7·payload756·의존31·ARM uv SHA를 확인했다. 이전 ARM 설치물과 native 입력38의 차이는 보정 client 한 파일뿐이며 새 capsule 빌드는 아직0이다. 최초 private 검증기는 map key를 짧은 경로로 기대해 exit1이었다. 원본 script/오류를 보존하고 v2에서 실제 repository-relative key 표기만 교정해 actual exit0으로 대조했으며 제품/TEST/manifest 변경·pytest 집계0이다.

정적13명령(Ruff/format·mypy680·OpenAPI/podresources/NRI/CRI proto·문서/diff·전체 수집·Go readonly build/vet/format)은 실제 exit0이다. 전체681파일 **21512건은 수집만·이번 소스의 전수 실행/통과0**이다. 새Python case10·새Go case0다. 다른 source1711개와 native 입력38·package payload756은 기존 pidfd 보정 소스와 동일하다. 기존 wheel7은 payload 동일성을 별도로 대조해 재사용할 수 있지만 과거 ARM/AMD capsule은 native client SHA가 달라 수정 native의 수용으로 relabel하지 않는다. v717의 같은 native 입력664/race664는 이전 관련 증거이며 이번 Go 시험 실행/통과에 가산하지 않는다.

원래 main/source1712 전수의21501통과/Finish 실패1과 별도885순서의884통과/Begin 실패1은 보존한다. 정확한 역사적 errno/원인 미확정을 현재 단독·관련 통과로 덮거나 pidfd 보정으로 해결됐다고 선언하지 않는다.

## 다음 개발·시험

**4a64082 main 통합 완료:** 커밋 전·커밋 후·통합 후 검토 actual exit0, source1713·native38·payload756·보존45·현재118/이전244 참조 대조를 완료했다. [실제 통합 기록](../evidence/v0718-main-integration-2026-10-17.json). 문서 후속까지 고정한 HEAD로 전체21512건 단회 실행을 시작하며 최종 통과는 대기한다. 문서 작성/통합 시점의 새 전수 실행·통과와 후보718 build는0이다.

관련 시험 실제 종료·원문/source 대조→검토·커밋·main 통합 후 **동일 후보/설치자 RC source를 고정해 전수1회**를 실행한다. 같은 source의 공식 offline CPU 후보/native ARM·AMD64/capsule 로컬 준비는 전수와 병행하되, 전수 수용과 실제 배포 승격은 분리한다. 새 build의 native 입력과 capsule/payload/lock·CLI/import를 실제 대조하고 기존 이미지/설치물은 보존한다. source가 달라진 이전 전수 통과를 가져오지 않는다.

이후 **P1-O3/R2:** 같은 build의 실제 user GPU·독립 allocation/end/fence·전체 inventory/host FD-VMA·S1/raw/archive/headACK/current·기존 중앙 비영 usage/release/원장/Credit·지원 다중노드/진척·ETA/중지/drain→같은 설치P2 offline/TLS/분리DB/migrate→owner bootstrap→check/API·CLI·worker/제한 자격/복구→P3 고정 지원 범위의 장애·upgrade·backup/restore/RPO·RTO/runbook/RC다.

실제 원격 전달/host 설치/새hook/RBAC/node/클러스터/보존35DB/GPU/회계 변경0이다. SQL001..062/uv.lock/원본11/동결45/native·서명 원문/dump·oldGap/Unknown180을 보존한다. 거절된 전달의 재포장 우회·OS/기존 설치 반복·Unknown 해제·선택 기능 확장0이며 첫 팀 사용 배포판은 미완료다.
