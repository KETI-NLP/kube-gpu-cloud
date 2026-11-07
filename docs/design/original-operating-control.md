# 원래 실행의 운영 반환 제어 연결

2026-11-07 · 기반 `0c23d878` · 실제 중앙/gateway `3e2de0ec` / schema068 유지.
[현재 상태](status.md) · [검증 기록](../evidence/original-operating-control-2026-11-07.json).

후속 [실제 두 노드 공급/준비](original-operating-control-installation.md)에서5ec9cace/986파일·새85543c92 prefix를
설치하고 wheel-only808통과·layout/native root/seed/CNI·독립 FIRST를 수용했다. 아래 공급 전 표현은 당시 이력이다.

## 실제 실행 전에 발견한 연결 누락

새 미예약 Draft `7fc3769c`와 profile `813ba17e/generation1`, 새 scope `348e6215/Ready5`를 유지했다.
두 노드의 현재 FIRST·인프라(W1 2개/Spark 3개)·원래 source/키/layout·빈 boot mount·이미지 archive를
대조하고 새 native attempt 두 개의 전체 packet을 실제 설치 UID0에서 순수 검증했다.
기존 native14 권한의 자기 holder2/egress2와 원래 caller를 만들고 TLS peer4개씩을 확인했다.
새 구역의 deny-only route slot2와 webhook coverage도 예약 전에 준비했다.

이 과정에서 v4 생산자·중앙 운영 심사·정산/claim 코드는 존재하지만, 원래 installer의 호출 통로가
관측 metadata3개만 허용한다는 누락을 확인했다. v4는 기존 GSP 관측 제어를 의도적으로 거절한다.
따라서 해당 관측 옵션을 강제로 붙이거나 권한을 완화하지 않고 **bootstrap/S1·예약·GPU 전에** 멈췄다.
실제 임시 객체4개는 원래 UID/RV로 정리했고 quota0·caller/tunnel 종료와 중앙35테이블 동일을 확인했다.
새 route slot2와 미예약 Draft/profile은 다음 실행 준비로 보존했다. 원래 source와 과거 사고는 그대로다.

## 기존 경로에 연결한 명시적 운영 모드

새 `operating_control`은 `gpu-platform-original-operating-control/v1`의 기동 전 옵션이다.
v4 bound/pending/independent template과 실제 execution에서 같은 값으로 전달한다.
기존 `observation_control`·물리/GSP/driver 옵션과 혼합할 수 없으며, 옵션 없는 기존 v4는 그대로다.
새 source/epoch·프로젝트·회계기나 가짜 사용량을 만들지 않는다.

private bootstrap packet의 `operating_tls`는 별도 profile을 쓴다. 기존 원래 stage의 exclusive0600·
파일/부모 fsync·현재 pin·FD custody를 재사용한다. 양쪽 TLS1.3 trust/EKU/시간/hostname·키 일치와
인증서 DER pin을 실제 메모리 handshake로 확인한 뒤에만 `127.0.0.1`의 임시 port를 연다.
외부 주소·사용자 선택 listener/FD·동시 관측/운영 TLS 입력은 거절한다. 자격 발급/운영 설치 수용은 별도다.

원래 child의 기존 bounded mTLS scheduler와 최초 Create의 Node를 사용한다.
service→plan→assembly→member→first/bound→issuer/lease→v4 execution/운영 source와 원래 policy를
현재 요청마다 대조한다. 같은 CA의 다른 인증서는 거절하며 원래 CRI peer와 인증서 peer를 혼동하지 않는다.
실제 native 종료 동작은 해당 operation으로 현재 중앙 권한을 재검사하고 metadata/생산자는 기존 Owned/state를 쓴다.
원래 native/producer/claim 경로의 권한·커널·source·원문/심사 확인은 계속 독립적으로 실행한다.
새 admission/source-live 전제를 transport에 추가해 이미 Owned인 실행의 중지를 막지 않는다.

| 요청 묶음 | 재사용하는 원래 경로 |
| --- | --- |
| state·terminate·delete·device-deny·기존 deadline 중지/조회 | 같은 Node의 native/커널/불변 journal |
| allocation 관측·운영 Close·allocation-flush | 기존 원래 allocator와 allocation outbox/head·ACK |
| 운영 반환 관측·recover·flush·review | 기존 독립 release source/원문·중앙 운영 심사 |
| claim-release | 기존 중앙 정산 영수증 확인 뒤 원래 claim CAS |

Create·Start·device-allow·새 deadline 설치·kill·물리 반환·GSP 관측/flush는 이 모드에 열지 않는다.
특히 기존 `observation-flush`는 GSP 전용이므로 운영 원문의 전달로 오인하지 않는다.
추가한 `allocation-flush`와 `release-operational-flush`는 이미 보존된 원문을 기존 outbox로 전달할 뿐이다.
전달/ACK/제어 응답은 반환·정산 권한이 아니며 모든 자기 인가 flag는 false다.

## 실패·경쟁·종료 경계

`OriginalInstallerPort.operating()`은 같은 Popen·pipe와 원래 pending request를 유지한다.
timeout 뒤 다시 쓰거나 FD/Node를 파일에서 복원하지 않는다. 실패/EOF·다른 요청 hash·target·권한 flag는
원래 불완전 결과로 남고 자동 재전송/정리/환불은 없다. 응답 유실 뒤 중앙/raw가 이미 commit됐을 수 있다.
원래 journal/outbox의 명시적 recovery만 사용한다.

원래 scheduler의 close는 이미 접수된 요청을 취소하거나 완료로 간주하지 않고 처리 종료를 기다린다.
그 처리 중에는 같은 수명의 current 검사를 유지하되 자기 drain flag를 새 권한 철회로 해석하지 않는다.
임의 settlement ID·source/graph/context 교체·권한 철회는 claim 해제를 허용하지 않는다.
동시 Close와 ACK 응답 유실은 원래 불변 기록과 lookup-before-retry로 대조한다.

## 검증 수준과 다음 필수 수용

관련23전체파일의 최종 고유 **808수집/808실행/808통과·신규70**, 실패/오류/skip/중복0이다.
transport 원래 묶음은325통과/Go cache 준비 오류20으로 exit1이었다. 보존 offline cache를 지정한
재검증에서도 긴 AF_UNIX 경로 오류20이 나서 짧은 새 TMP 경로로 해당 전체파일20개를 같은 코드로
수집/실행/통과했다. 예비/실패/재실행 수를808에 더하지 않으며 모든 원래 출력은 보존했다.
최종 네 묶음의 Python/SQL/config2,375 SHA는 같고 새 `/tmp` PG는 종료했다.
Ruff/format12파일·mypy10모듈을 통과했다. 전체 저장소 수집/전수·설치본 시험은 미실행이다.
새 시험은 실제 로컬 TLS/FD/pipe/journal/outbox와 명시적 TEST 커널/GPU/current ports를 구분한다.
기존 실제 로컬 API/새 `/tmp` PostgreSQL의 운영 심사·원자 정산·claim 통합 회귀도 함께 검사한다.
보존35DB 비기동·SQL001..068·uv.lock·원본11·동결45·내구92·기존 CPU 관찰 코드는 유지한다.

실제 node 공급/설치본 검증·새 prefix 최초 준비는 위 후속에서 완료했다. 원래 bootstrap/S1·사용자 GPU·비영 정산은 아직이다.
다음은 **이번 설치/준비 prefix를 같은 새 Draft/profile/route의 원래 수명·운영 TLS와 연결해 예약 전 S1 →
같은 실행의 GPU 계산·독립 원문/headACK·실제 종료/재실행 차단·비영 중앙 정산·예약/hold/claim 반환**이다.
미기동 packet은 원래 준비 자료로 보존하고 변경 설치/current에 맞춰 입력을 작성한다.
종결된 과거 attempt·FD/수명은 채택하지 않으며 완료된 gateway/권한 설치는 반복하지 않는다.
이후 지원 다중노드/장애 P1→동일 설치 P2→P3/고정RC·전체 회귀·비영 원장 복원으로 마친다.
