# 확정 native 원문의 기존 source outbox 선보존

기준 `bd1c2a13` / v0.829 후속 / schema064. [검증](../evidence/native-commit-source-copy-order-2026-10-29.json). 새 복구기·guardian·권위·source·회계기·SQL을 만들지 않고 기존 allocation publisher의 순서를 보정했다. 과거 health 내부 예외의 원인을 새로 확정한 작업은 아니다.

## 원인과 구현

기존 issuer는 `GPUAllocationOpen`/`GPUAllocationClose`에 원래 snapshot을 먼저 확정한다. 그런데 publisher는 동일 원문의 전송용 `AllocationSnapshot` 사본을 native journal에 추가한 뒤에야 source outbox로 복사했다. 추가 기록이 실패하거나 응답을 잃으면 **원래 native commit은 존재해도 전달 가능한 outbox 사본은 없었다.** Open/Close × mirror commit 전/후 응답 유실 4실패로 재현했다.

기존 `raw.projected`의 서명 검증된 committed prefix를 같은 outbox에 먼저 복사하고, 그 뒤 기존 전송 이력을 기록한다. 일반 관측은 여전히 원래 `AllocationSnapshot` commit이 먼저 필요하다. 원래 lease·source/session/key/등록/scope·target·prefix 검사를 유지하며 새 timestamp·Open/Close·driver/end/fence 증거를 만들지 않는다. 원문 복사 실패 시 mirror는 진행하지 않는다. mirror만 실패하면 signed source 사본을 보존하고, 기존 독립 source CLI가 이를 전송한다. 같은 원래 publisher의 재개는 source-ahead prefix를 대조해 빠진 mirror만 기록한다. 32경쟁에서도 grant·native 효과·원문 생성은 반복하지 않는다.

## 복구·권위 경계

전송 성공/ACK는 실행·물리 반환·fence·정산 허가가 아니다. 기존 native/중앙 현재 권한·CAS·멱등 journal·원장·Credit·Unknown 경로는 변경하지 않았다. release 생산자는 이미 committed fact를 직접 같은 outbox로 복사하므로 별도 경로를 추가하지 않았다.

이번은 **확정 native 원문의 복사 앞에 불필요하게 놓인 전송 이력 쓰기**를 제거한 것이다. native commit→outbox commit 사이의 모든 장애를 원자화한 것은 아니다. outbox에도 복사되지 않은 원문은 기존 strict `RuntimeAllocationRawRecovery`/`RuntimeReleaseRawRecovery`의 원래 bootstrap/서명 prefix·writer lock·committed Close/fact 조건을 계속 요구한다. hot/불확실 native journal은 수리·채택하지 않는다. 원래 FD·생산자 전체/host 소실의 독립 보존·제어와 실제 GPU 권위 수용은 미완료다.

## 실제 로컬 시험과 TEST 경계

최종 고정된 같은 **4439파일 SHA**에서 관련 **11전체파일489수집/489실행/489통과(신규20)**다. 중복 없는256+233·실패/오류/skip0·경고4·JUnit 합1397.175초이며 병렬 wall time이 아니다. collection/JUnit ID를 정확히 대조했고 각 새/tmp PostgreSQL teardown 후 pidfile0이다. 전체 프로젝트 수집/회귀와 실제 GPU 시험은0이다.

원래 Open/Close의 mirror·source 쓰기 전후 응답 유실, expiry/권한 상실 뒤 같은 원문 재개, 32경쟁, 미확정 native 원문·source key/session/비원래 prefix 거절을 검증했다. 기존 복구 fixture는 mirror 실패를 이용했으므로 새 순서에서는 이미 source에 복사된 상태가 되어 첫 관련 실행에서10실패가 발생했다. 보조 함수 `close_without_transport`만 **source 쓰기 실패**로 옮기고 retained Open1 단언을 추가했다. 기존 TEST 함수·성공/거절 단언과 제품 guard는 유지했다. 이후 관련11전체파일을 새 고정 소스에서 전부 재시험했다.

실제 자기 native **저장소** writer의 spilled 미완료 SQLite transaction이 대기하는 동안 또는 pidfd SIGKILL 후, 기존 원래 outbox를 별도 공식 CLI로 전송했다. 고정 CA/hostname/connect-address의 로컬 TLS→실제 API 로직/TestClient·새PG 수락 뒤 socket 응답 유실→새 CLI receipt 조회/ACK·중복 POST0→현재 source 철회 거절을 수용했다. 강제 종료 뒤의 native DB/rollback journal은 strict recovery 거절 및 나머지 전송 후에도 같은 해시이며 source 원문/envelope도 같다. ledger/usage_intervals는 **행 수 불변만** 확인했다. 전체 Credit/DB 내용 불변·실제 native GPU 호출/전체 producer SIGKILL·물리/fence·비영 정산 수용은 아니다. privileged/native/end 양성은 TEST다.

초기4재현실패·예비136/18통과·첫 관련256통과 및223통과/10fixture실패의 **647실행**은 최종489에 가산하지 않았다. 감사76참조에 실패와 보정 이력을 보존한다. lint/format3/type1·diff/design, SQL001..064/uv.lock·원본11/동결45를 대조했다. `/tmp` 공간 확보는 사용자가 없는 완료 과거 TEST ELF24개/합367,408,200bytes만 fuser·해시/bytes/uid/gid/mode 대조 후 보존 볼륨으로 이동했다. 원문/SQLite/socket/현재 fixture 이동·자료 삭제0이며 실행 inode 권위 보존으로 주장하지 않는다.

## 공급과 다음 필수 개발·시험

개발 payload는 **911 / 1194879d2c04b84ce54fa463582601c1c6f71fe7c845b5616aaacd92c2c45d98**, 기존 agent1모듈 변경·미공급이다. 실제 ARM b0b5/중앙317은 이전 이력이며 이번 실제 cluster/node/GPU/서비스/기존pilot DB/source/Unknown/Credit 조회·변경과 보존35DB 접근은0이다.

다음은 남은 native commit→outbox 미복사 구간과 원래 FD/전체 생산자 소실의 독립 보존·제어, 막힌 native IO/host 복구·적격 실제 allocation/end/fence다. 이어 같은 실행의 P1 source/S1/Raw/archive/headACK 유실·재전송/재시작/current·기존 중앙 비영 GPU/LWS/지원 다중노드 정산→동일 설치P2 공식 사용자 여정→P3 배포·장애·복구/고정RC·최종 전수를 완결한다. 필요한 후보 공급에 미공급 cohort를 함께 고정하며 완료 중지/같은 설치·Rancher 이동이나 선택 기능을 반복하지 않는다. **첫 배포판 미완료**다.
