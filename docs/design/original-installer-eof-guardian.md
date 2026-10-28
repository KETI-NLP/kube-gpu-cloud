# 원래 설치 제어 스트림 EOF의 단회 frontend 중지

기준 `342976b9` / v0.829 후속 / DB schema064. [검증](../evidence/original-installer-eof-guardian-2026-10-28.json). P1-O3/R2의 발행 후 부모 소실 복구 중, **원래 원격 프레임은 살아 있고 그 설치 제어 입력이 EOF가 된 경우**의 종료 공백을 보정한다. 전체 owner/host 소실·독립 GPU 반환/fence·정산을 완성한 것은 아니다.

## 재현과 구현

기존 `runtime_original_native_frame._main`은 활성화 뒤 원래 명령 스트림이 EOF가 되면 곧바로 `_retain_uncertain_originals`로 들어갔다. custody/FD를 보존하지만 이미 만든 frontend에는 기존 stop을 요청하지 않았다. 로컬 CPU/pipe·실제 Popen/pidfd와 기존 manager를 이용해 중지 누락을 재현했다. 과거 실제 health 실패의 내부 원인이라고 소급 확정하지 않는다.

설치자1파일에 `_retain_after_input_loss`를 추가하고 EOF 뒤의 기존 retention 호출1곳만 연결했다. 원래 driver의 manager가 있으면 기존 `stop_frontend()`를 호출한다. 원래 driver의 process/thread·정책 검사는 그대로며, 기존 manager의 lock·Popen/pidfd pin·`stop_attempted`가 단회 SIGTERM과 후속 관찰을 소유한다. 새로운 숫자 PID 선택/탐색·SIGKILL·frontend 재시작·외부 프로세스 채택은 없다. manager가 없으면 중지 대상도 추측하지 않는다.

stop의 True/False나 OSError/ValueError/KeyboardInterrupt/SystemExit 결과와 무관하게 **같은 tuple/ExitStack/custody/FD를 기존 retention 함수에 넘긴다**. 오류 원문·자격은 출력하지 않고 자동 재시도/close/route restore/중앙 취소/refund는 하지 않는다. 성공한 frontend 종료도 원래 native/GPU 종료·전체 backing 반환·미래 실행 차단의 증거가 아니다. 기존 S1·raw/Gap·사용량/원장/Credit의 판단 경로를 바꾸거나 새로운 EOF 반환 fact를 만들지 않는다.

새 helper 밖의 AST는 typing NoReturn import와 이 단일 호출 치환을 제외하면 기준과 같다. 기존 poll·명령 거절/재관찰·activation·start·observation·stop·restore·close·바깥 예외 retention은 그대로다. timeout·부분/잘못된 응답·단순 관측 누락을 이 EOF 분기로 바꾸지 않는다. 이미 닫혔거나 활성화하지 않은 프레임은 이 guardian 분기에 들어가지 않는다.

## 적용 한계와 공급 경계

EOF를 읽는 명령 루프에 도달한 살아 있는 원래 프레임의 fail-stop 요청이다. 진행 중 start/RPC가 막혀 루프로 돌아오지 못하거나 원격 프레임 자체가 SIGKILL/host loss로 사라진 경우에 대한 독립 watchdog/복구를 구현했다고 주장하지 않는다. 별도 프로세스가 이전 transcript의 FD/owner를 채택하거나 현재 권한 검사를 우회하는 기능도 아니다. stop이 실패/불명확해도 retention을 유지하고, operator의 기존 명시적 복구 및 적격 독립 증거가 필요하다.

공식 packet은 기존 방식대로 현재 `runtime_original_native_frame` 소스를 내장·대조한다. 제품 package909/26f4c963·native 바이너리·별도 FIRST probe 소스·uv.lock·SQL64는 바뀌지 않아 동일 wheel/캡슐을 재빌드하지 않는다. 이번 신규 packet의 실제 pilot 전송/host 기동은0이다. 직전 실제 ARM26f4 비활성 설치나 중앙317ef965를 이 guardian의 실제 GPU 수용으로 표시하지 않는다. 새 host-level observer·권한·노드/서비스 변경도 없다.

## 실패·경쟁·재시작 검증

새16개는 상태/오류 계약10개와 실제 CPU/pipe/pidfd 시나리오6개다. 정상 입력 pipe 닫힘과 **유일 writer 부모 프로세스의 실제 종료**를 각각 시험한다. 열린 pipe에서의 관측 지연에는 stop이 없고, EOF에서만 원래 frontend에 단회 요청한다. stop 전 실패/신호 뒤 실패·SIGINT/TERM에도 controller/FD와 원래 stack이 보존되고 추가 stop·close가 없음을 확인한다. 강제 종료는 자기 disposable TEST 프로세스의 알려진 pidfd 정리에만 사용한다. GPU/kernel authority의 양성 선언은 TEST다.

안정화된 동일 소스의 관련14전체파일 **389수집·389실행·389통과(신규16)**, 실패/오류/skip0·경고2·JUnit488.783초·collection/JUnit exact다. 기존32경쟁자/단회 stop·current 철회/실패·재시작 거절·bootstrap/packet·중앙 부분 취소·관측 TLS/원문 계약을 함께 회귀했다. 전체 프로젝트 회귀는0이다. 새 `/tmp` PG fixture만 사용했고 teardown 뒤 그 범위 pidfile0이다.

첫 보조 harness는 wrapper `main` 대신 실제 `_main`을 선택하지 않아10실패였고 제품 재현으로 세지 않는다. 이를 고친 변경 전10개에서 **9실패/1통과**로 누락을 재현했다. 보정 집중13·추가 부모 소실 집중16은 최종389에 가산하지 않는다. 첫 관련389의328통과/22실패/39설정오류는 긴 시험 경로가 기존 Unix socket107byte 한도를 넘은 결과였다. 짧은 새0700 `/tmp`의 대표2사례가 통과한 뒤 **제품/TEST SHA와 전체389개 목록·순서를 그대로 유지**해 최종 재실행했다. 제품의 경로/권한 검사를 완화하거나 실패 사례를 제외하지 않았다. 처음 타입 검사의 import 문맥 오류는 source MYPYPATH로 바로잡았으며 제품 조건 변경은 없다.

입력4400파일 SHA·대상 lint/format/type·diff/design·허용 외 AST·원본11/동결45·SQL64/lock을 확인했고 감사59참조를 보존했다. 보존35DB·실제 클러스터/GPU/source/Unknown/Credit 접근·변경0이며 이전 실제 상태를 새 조회로 표시하지 않는다.

## 다음 티켓

P1-O3/R2의 **원격 원래 프레임 자체 소실/막힌 in-flight 연산의 독립 guardian·내구 복구와 적격 실제 allocation/end/fence 생산 경로**가 남는다. 기존 발행 전 S1 metadata/checkpoint는 완료 이력이고 이번 EOF 보정도 반복 작업으로 등록하지 않는다. 같은 실행 source/S1/Raw/archive/headACK 유실·재전송/재시작/current·기존 중앙 비영GPU/LWS/지원 다중노드 정산→동일P2 공식 사용자/복구 여정→P3 배포/장애/복구·고정RC·최종 전수는 미완료다. 첫 배포판 목표를 축소하지 않는다.
