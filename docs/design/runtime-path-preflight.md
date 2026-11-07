# 원래 runtime 경로의 예약 전 교차 검증

2026-11-08 · 중앙/gateway `3e2de0ec` · 노드 제품 `a9bb9961`/03531b09·986파일 · schema068.
[현재 상태](status.md) · [남은 필수 범위](../handoff/sol-development/04-remaining-work.md) ·
[검증](../evidence/runtime-path-preflight-2026-11-08.json).
첫 배포판과 정상 사용자 GPU·비영 중앙 정산은 미완료다.

## 실제 실행과 원인

새 deployment `00f2b858-4c9e-4812-98ed-6c344e8567c7`, group `6bb61cc1-b8f6-4f40-bbcd-1b64671d613e`,
attempt `dead61d8-f633-4c75-89a1-1f947b533248`를 같은 설치에서 실행했다.
직전 Pending 보완 뒤 양 publisher 준비와 첫 전체 Ready를 통과했으나 첫 Spark bind가 거절됐다.
원래 공개 진단은 `host-runtime:136`의 입력 검사 실패다. 해당 설치 코드와 원래 입력을 대조해
template의 upstream RPC가 `host-cri.sock`, 실제 전용 containerd가 `containerd.sock`을 요구함을 확인했다.
network 경로와 유효 config 원문은 일치했다. 더 높은 권한·driver·GPU 아키텍처 문제로 해석하지 않는다.

역사적 개인 author의 소켓 선언이 잘못됐고, 기존 예약 전 검사는 template과 daemon의 관계를 검사하지 않았다.
원래 실패 packet/해시·과거 author는 수정하거나 재전송하지 않는다. 개발 호스트에서 원래 전체 compiler를
실행하려던 진단은 노드 전용 pinned 파일 부재로 거절됐다. 이를 우회하지 않고 원래 선언과 실제 진단을 따로 대조했다.

같은 원래 owner로 공식 중지하고 frame2 exit0·자격/FD 정리·no-runtime-attempt를 확인했다.
activation/start·사용자 GPU·비영 정상 정산은0이다. 관측2개 exit0/restart0, 보고 수명555/545초와 raw49/139를 보존했다.
처음 terminal 조회가 아직 nonterminal이었던 기록도 보존하고 종료로 표시하지 않았다.
이후 긍정적 terminal을 새 기록으로 확인한 뒤 원래 journal의 알려진 UID 총26개와 자기 caller만 정리했다.
S1 각12,288/합계24,576바이트·SHA/head, source119, 복원된 소켓 소유권/모드와 기존 설치/boot를 확인했다.
Pod 부재·프로세스 종료·소켓 복원을 물리 반환이나 회계 권한으로 바꾸지 않는다.

## 구현 계약

기존 `first_runtime_config`가 부작용 없는 교차 검사를 수행한다.

- template prefix는 실제 daemon prefix와 같아야 한다.
- template RPC는 같은 prefix의 `/state/containerd.sock`, network directory는 `/state/netns`여야 한다.
- static TOML의 root/state/gRPC 주소를 대조한 뒤 기존 명시적 image-store 변환만 적용한다.
- template의 runtime config base64는 실제 daemon에 전달할 유효 원문과 바이트 단위로 같아야 한다.
- 독립 cache root와 기존 mount profile/pin 검사는 유지한다. 경로를 자동 수정하거나 추론하지 않는다.

host packet 생성은 source capture/전송 전에 검사하며 원격 frame도 private 자격 쓰기/host 동작 전에 재검사한다.
별도 packet builder 우회도 원격에서 거절된다. 이전 통과를 캐시하지 않고 매 새 입력을 검사한다.
이 검사는 원래 실행 신원/권한·CAS·현재 source/raw/headACK·불변 journal·중앙 원자 회계를 대신하지 않는다.
host frame만 바뀌므로 노드986 재공급·RBAC/source/driver/reset·서비스 변경과 새 회계기는 없다.

## 검증과 다음

관련13전체파일은 **488수집/488실행/488통과**, 신규42·실패/오류/skip/중복0·경고2·76.62초다.
잘못된/누락된 RPC·prefix/netns·static state/gRPC·유효 원문 drift, packet/원격 재검사,
통과 후 입력 변경·원문 불변·기존32경쟁 호출을 포함한다. 실제 native/GPU 응답은 TEST이며 실제 권한이 아니다.
새 `/tmp` PG 종료·소스 고정·Ruff/format3·mypy1·SQL68/lock/원본11/동결45/내구92·보존35DB 비기동을 확인했다.
초기488수집 중467통과/21 setup 오류는 Go offline cache 환경 누락이었다. 원본을 보존하고 최종488에 합산하지 않는다.
직전551/947도 합산하지 않으며 전체 저장소 수집·회귀는 아직이다.
원래 두 실패 입력은 변경 없이 새 검사에서 거절됐다. 메모리의 별도 올바른 authoring 예시가 순수 검사를 통과한 것은 실제 새 실행 수용이 아니다.

이번 사고 `a0ecec30-1e6a-49f9-85a9-25155265df13`만 기존 공식 절차로 종결했다.
원래 admission 거절·S1 inode 불변 봉인/쓰기 열기 EPERM과 기존 source의 자기4KiB 생성·해제·종료4기록/노드를 확인했다.
별도 기존 플랫폼 계정의 원자 결정 `dacc5023-e543-4a93-9049-58354001fa24`로 해당GPU2/hold1,020μC·quota6만 반환했다.
분리 계정은 독립된 사람의 심사가 아니다. 결정35테이블7변경/28동일·금액0의 기존 사고 표지/event/audit/idempotency 각1이다.
같은 키 재전송/최종 읽기의 추가 쓰기0·이전 사고/GET8/route UID·spec/설치/boot/system0 보존을 확인했다.
과거 사용량 Unknown·영구 retirement·손실/상한 null·물리 반환/정상 정산 false를 유지한다. 임의 SQL/timeout 반환은 없다.
원래 실행468참조·공식 복구177참조·로컬14참조 audit에 결과를 고정했다.
다음은 새 독립 author에서 upstream 소켓을 **준비/해시/publish 전** 정확히 선언하고 양 packet을 예약 전에 검증하는 것이다.
같은 새 정상 실행의 GPU·독립 원문/headACK·긍정적 종료/차단·비영 usage/release/원장/Credit/claim CAS P1-O2/O3를 수용한다.
그 뒤 지원 다중노드 학습/LWS/ETA·실패/경쟁/재시작 P1 → 같은 설치 offline/TLS/분리DB/공식 사용자 여정 P2 →
비영 복원/RPO·RTO/고정RC·전체 회귀/runbook P3다. 필수 개인 glue 공식화는 P2에 남으며 사고 종결은 정상 정산 수용이 아니다.
