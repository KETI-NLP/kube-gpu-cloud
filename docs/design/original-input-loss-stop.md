# 막힌 제어 작업과 원래 frontend 종료 요청 분리

기준 `2711ad77aafc20625bc30704a413e188bca91504` / v0.829 후속 / schema064. [검증](../evidence/original-input-loss-stop-2026-10-29.json). 기존 [EOF 보존·독립 S1 정리](independent-stop-existing-s1.md)와 원래 manager의 단회 pidfd TERM을 재사용한다. 새 daemon·actor·권위·회계기는 없다.

## 원인과 변경

기존 frame은 명령 처리 중에는 다음 stdin EOF를 읽을 수 없고, manager `stop()`도 `_start`/원문 복구 등과 같은 metadata 잠금을 기다렸다. 실제 자기 CPU 자식·원래 pidfd로 **metadata 잠금 보유 중 stop이 완료되지 않는 1실패**를 재현했다. 이는 로컬 제어 경로의 결함이다. 과거 실제 클러스터 health의 내부 예외는 기록이 없으므로 Ollama·AMD·Rancher 또는 이 잠금을 그 예외의 확정 원인으로 연결하지 않는다. Spark Ollama 정상 중지는 완료 이력이며 반복하지 않는다.

공식 frame은 bind/activation/frontend 전에 같은 stdin pipe/socket의 원래 FD를 복제해 `OriginalInstallerInputLifetime`에 보존한다. poll은 HUP/RDHUP만 감시한다. 패킷을 읽거나 POLLIN으로 busy-loop하지 않고 공유 OFD flags도 바꾸지 않는다. PID·원래 inode/flags·thread·한 번 결속한 manager를 대조한다. 읽지 않은 패킷이 남아도 입력 단절을 알 수 있다. poll/FD 감독 실패는 deny 상태이지 만들어낸 EOF나 producer 종료가 아니다.

manager의 `request_stop()`은 새 작업 거절 Event를 먼저 설정하고 **별도 stop 잠금**에서 기존 원래 pidfd TERM을 최대 한 번 요청한다. metadata 잠금·새 권한/Ready 검사·PID 탐색을 기다리지 않는다. 입력 감시 잠금을 풀고 stop을 요청하며 thread join도 그 잠금 밖에서 한다. 원래 pidfd pin 발행과 기존 stdin 진입 gate는 stop 잠금으로 직렬화한다. Popen/pin이 아직 없으면 신호 대상을 만들지 않고, 같은 시작 작업이 뒤의 gate 검사에서 거절된다. 불확실 TERM은 원래 attempted 상태를 보존하고 재시도하지 않는다.

기존 `observe()`·Owned·원문 복구 본문과 현재 권한/CAS/원장/Credit 경로는 바꾸지 않았다. `close()`는 stop과 직렬화하되 live/불확실 자식·미회수 원래 FD를 버릴 수 없다는 조건을 유지한다. first driver는 입력 소실 뒤 **새 activate/start만** 거절한다. 원래 stop/관측/Owned/Raw/restore는 새 입력 생존 조건에 묶지 않는다. 기본 선택 인자 None의 기존 호출 계약·frame wire는 유지한다. 기존 EOF TEST helper는 수동 stop-only manager의 새 잠금/Event/policy 두 줄만 초기화하며 기존 TEST 함수는 그대로다.

## 증거 수준과 시험

같은 **4455파일 SHA**, 관련 **12전체파일 389수집/389실행/389통과(신규52)**다. 중복 없는250+139·실패/오류/skip0·경고6·JUnit 합406.034초이며 병렬 wall time이 아니다. source 전후·정확한 collection/JUnit ID를 대조하고 각 새/tmp PostgreSQL 종료 후 pidfile0을 확인했다. 전체 프로젝트 수집/회귀·실제 GPU 시험은0이다.

- 실제 자기 CPU 자식·pidfd, pipe/socket 단절·미독 패킷, metadata 잠금 보유 중 종료, 별도 CPU controller의 막힌 read/원래 FD 표식 보존, 자기 writer 종료를 검증했다. 프로세스가 보고한 숫자 PID를 신호 대상으로 채택하지 않는다.
- 단회 stop32경쟁·close32경쟁·fork 전 mutex 거절·poll/thread 생성 실패·borrowed FD 소실·불확실 신호/재시도0·다른 manager 대체 거절을 검증했다.
- 실제 `OriginalKubeletManager` 생성/자기 CPU 자식 metadata publication과 입력 단절을 연결했다. 원래 copies는 명시 close 전 유지된다. 생성 전/Popen 반환/private input 작성 뒤 단절은 기존 child gate 진입 전에 거절한다. Root/native 양성은 TEST이고 실제 비권한 native 기동은 계속 거절된다. TEST는 그 거절 뒤 CPU 자식만 pause하며 GPU 성공을 만들지 않는다.
- first driver의 constructor/activate/start 거절과 기존 restore 위임을 분리했다. 기존 FD/custodian/EOF/installer/prefix Raw 운반·로컬 API/TLS·새PG 회귀를 포함하지만 새 physical/정산 fact를 생산하지 않는다.

예비 결과는 최종389에 가산하지 않는다. 원래 잠금1실패, TEST poll injector가 pidfd poll까지 바꾼2실패, 닫힌 객체를 다시 관측한 TEST teardown2오류를 보존한다. 두 TEST 오류 원인을 고치고 고정 소스의 관련 전체파일을 다시 실행했다. 정적 검사는 정확한 저장소 MYPYPATH로 lint/format6·type3·diff/design을 통과했다. 초기 MYPYPATH 없는 타입 검사의 import 해석 오류는 제품 변경으로 우회하지 않았다.

## 유지 경계·공급·다음 작업

이 감시 thread는 **같은 interpreter/frame/host**에 있다. 전체 frame/host 소실을 견디는 FD keeper가 아니며 막힌 native IO를 강제 취소하지도 않는다. 원래 CPU pidfd 종료·입력 EOF·TERM·metadata 보존을 GPU 물리 반환/fence/current allocation·정산 권위로 올리지 않는다. 마지막 검사 직후 소실 경쟁도 atomic hardware fence로 해석하지 않는다. 활성화 도중 manager가 아직 없으면 새 시작을 막을 뿐 원래 route/S1 불확실성은 보존한다. 자동 restore·Unknown/Credit/slot 해제는 없다.

개발 package payload **911 / 75ad2b7c973eb0ac020effc17859ac19cdd8a5c462ee33b358f9eb019fbfc988**, agent1/script2 변경·미공급이다. 실제 ARM b0b5/중앙317은 이전 이력이며 이번 실제 cluster/node/service/GPU/기존 DB/source/Unknown/Credit 조회·변경/보존35DB 접근0이다. SQL001..064·uv.lock·원본11·동결45를 보존했고 이번 자료 이동/삭제0이다. 비공개 감사82참조와 source/수집/JUnit/static을 보존했다.

다음 필수는 원래 FD/전체 producer/frame 소실의 독립 보존·제어, 불확실 native transaction/실제 in-flight IO·host 복구와 적격 실제 allocation/end/fence다. 이어 **같은 실행 P1 source/S1/Raw/archive/headACK·재전송/현재성·기존 중앙 비영 GPU/LWS/지원 다중노드 정산 → 동일 설치 P2 공식 사용자 여정 → P3 고정 장애/복구/RC·최종 전수**를 수용해야 한다. 완료 입력 감시/중지·같은 설치·Rancher 이동을 반복하지 않으며 첫 배포판은 미완료다.
