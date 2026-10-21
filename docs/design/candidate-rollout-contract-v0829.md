# v0.829 — 실제 공급 전에 후보의 공식 rollout 계약 고정

기준 `27c38a7`/schema062. [현재 상태](status.md) · [검증](../evidence/candidate-rollout-contract-v0829-2026-10-21.json) · [원래 Root-Free S1](original-root-free-s1.md).

## 발견한 필수 계약 누락과 최소 보정

최신 Root-Free S1을 포함한 offline 후보를 준비했으나, 공식 `scripts/update_release_pilot_runtime.py`의 닫힌 release 집합은 `v0.732`까지여서 새 후보 `v0.829`가 `PilotRolloutInputInvalid`로 거절됐다. synthetic target/kubeconfig와 외부 I/O 금지 runner를 사용한 실제 로컬 호출에서 재현했으며 cluster I/O·쓰기0이다. 설치 불가능한 후보를 전수로 고정한 순서 누락을 숨기거나 다른 label/installer로 우회하지 않는다.

생산 변경은 **정확한 v0.829 한 literal**이다. 범위/임의 최신값·새 issuer/회계기·SQL·권한 완화는 없다. 같은 subject/cluster/namespace/node UID/boot·현재 권한·Secret/Deployment resourceVersion CAS·응답 유실/멱등 복구·비 release DSN/OIDC/API TLS/archive/catalog/worker 보존을 그대로 쓴다. 인접828/830·개행829는 여전히 외부 I/O 전에 거절한다. 검증된 설치 버전 literal은 GPU/fence/정산 권위가 아니다.

기존 parameterized TEST에 양성7(응답 유실1·schema062 dry-run/apply2·foreign 마지막 target 사전 거절1·subject/boot/namespace 변경3)과 음성3을 추가했다. 변경 전10건은3통과/7실패로 누락을 드러냈고 변경 후 관련11파일588건이 모두 통과했다. **source2093 `e4d3a5ed`에서1764 phase/literal child ID/JUnit·4driver exit0·실패/오류/skip0**을 대조했다. 두 파일만 다르고 다른2091 source·제품 payload867·native 입력은 같다. 정적4/mypy1 통과다. red/과거/준비 결과를588에 합산하지 않는다.

## 원래 전수는 성공이 아니라 명시 중단 이력

`27c38a7`/source2093 `11d0603f`의 전체901파일27364건을 수집하고 원래8driver에서 실행했다. 위 필수 계약 누락 확인 후 **정확한 자기 PID/start/UID/부모/pytest argv를 검사한 pidfd에 SIGINT를 한 번씩** 보내 정상 중단을 요청했다. 시간/관측 만료/조용함 때문에 중단한 것이 아니며 coordinator/foreign process/node/GPU/보존35DB에는 신호0이다. 소스는 원래 reader 종료까지 바꾸지 않았다.

실제 종료 결과는 call181통과·547보고(setup185/call181/teardown181)이며 전수 통과가 아니다.8개 pytest exit2, 이 중4driver는 interrupt 중 `tmp_path`의 `StashKey` 종료 처리 오류로 exit1, 나머지4는 exit2다. 이 오류도 보존하며 실패/오류 없는 전수로 표시하지 않는다. 중단/미착수 사례를 통과에 넣지 않는다. 자기 driver는 모두 실제 종료했고 새 /tmp PG pidfile 잔여0이다.

부모 collection과 자식 collection의 import-time UUID4 parameter 값11개가5 TEST 모듈에서 달라지는 것을 확인했다. 원래 자식 literal ID와 해당 phase는 그대로 보존하며 파일별 collection coverage는27364로 일치한다. 이를 GPU/source 원문 정규화에 적용하지 않는다. 최초 감사의 부모 UUID literal 동일성 단언 실패도 별도로 보존했다. 다음 전체 감사도 **실제 각 자식 collection→phase/JUnit/exit**를 대조한다.

## 새 offline 산출물과 실제 수용의 구분

제품 source는 `27c38a7` 그대로다. 새 wheel7의 payload867·native AMD64/ARM64 각3·v6 capsule2의45파일+manifest/regular46·의존31·현재 uv.lock export를 대조했다. AMD fresh 환경은 import39/CLI27·의존31을 실행했고 ARM은 실행0이다. Root-Free S1과 preclose/native guard를 포함한 로컬 CPU 이미지의9개 핵심 모듈을 installed site-packages에서 확인했다. 무네트워크·RO rootfs·비특권·host mount0 smoke이며 registry push/node import/rollout0이다.

로컬 `gpu-platform-pilot-runtime:local-v0829`의 config ID는 `sha256:1edcfa5829f9724f3c83772e8b1ddc82e8dc0b80a8987db317a70847d5224231`이며 registry digest가 아니다. gzip131953016byte는 기존134217728byte 한도 안이다. 이전 이미지33개를 보존했다. 산출물169개 감사에서 처음 native 경로를 `native/linux-ARCH/NAME`으로 잘못 기대한 오류를 보존하고 실제 `native/NAME-linux-ARCH`에 맞춰 감사만 고쳤다. build/capsule/시험 재시작은 없었다.

이번 installer literal은 package/native payload를 바꾸지 않으므로 산출물 bytes는 그대로 사용할 수 있다. 그러나 과거 전수/설치 수용을 새 소스의 통과로 relabel하지 않는다. 직전 읽기 전용15명령에서는 두 node/boot/namespace UID·Ready와 제품4 Deployment의 image718/ready1을 확인했다. 그 조회와 LOCAL 산출물은 실제 source/S1·physical/fence·LWS 비영 정산 수용이 아니다. Unknown/Credit/slot·업무·DB35 변경0이다.

## 다음 개발·시험

공급에 필요한 공식 계약과 문서를 먼저 검토·커밋한 뒤 **같은 후보 source를 다시 고정해 전체901파일27374건을 실행**한다. 현재27374는 수집만·전수 실행0이다. 실제 전체 종료/실패·phase/JUnit/정리·보존을 감사하기 전에는 공급·RC 수용을 선언하지 않는다. 종료가 늦거나 관측이 만료됐다는 이유로 원래 실행을 다시 시작하지 않는다.

이후 P1-O3/R2-A의 동일 공식 설치 실제 원래 source/S1/current·내구 Raw/archive/headACK·exact580 적격 backend/선행 witness/독립 allocation/end/fence/전체 FD-VMA→같은 사용자 GPU/LWS 비영 중앙 정산·지원 실제 다중노드→동일 P2→고정P3/RC·복구·최종 안정 source 전수를 수용한다. 완료 OS/동일 ALL 거절·선택 진단·새 전역 queue/heap 조건은 반복·추가하지 않는다. **첫 배포판 미완료**다.
