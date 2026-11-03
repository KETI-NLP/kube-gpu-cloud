# 원래 관측 TLS 제어의 요청 IO와 처리 응답 대기 분리

2026-11-03 · 기반 `f940222c` · v0.829 후속 / schema067.
[검증](../evidence/control-response-wait-2026-11-03.json).

## 확인한 결함과 구현

원래 main 소스의 observation-reference 전체34개는33통과/1실패였다.
종료 이력의 응답 유실→같은 원래 Planned 이력 복구는 완료됐지만 마지막
`observation-flush`가 `RuntimeControlOutcomeUnavailable`로 끝났다.
제품 함수를 바꾸지 않는 pytest 예외 체인 기록에서 단일 사례1실행/0통과/1실패와
**RuntimeControlError→TimeoutError**를 확인했다. 위치는 TLS client의 응답
`read_frame`이며 요청과 응답이 같은10초 end를 공유했다. 이를 권한/stdio/실제 GPU 실패로 바꾸어 해석하지 않는다.

`runtime_control_transport.py` 한 모듈에서 클라이언트의 처리 응답에만
고정 `RESPONSE_SECONDS=60`을 적용했다. connect/TLS·요청 전송과 서버의 packet read/write는
기존 `IO_SECONDS=10`을 유지한다. 응답 프레임 전체에 하나의 end를 적용하며 chunk마다 갱신하지 않는다.
프로토콜v1/필드·허용 operation·원래 target/custody/issuer·TLS1.3/server DER pin·현재 권한과
creator→journal lock 순서·flush 전후 현재성·원자 회계는 불변이다.
native/sensor/grant 기한, 자동 취소/재전송·새 source/권위/회계기는 추가하거나 바꾸지 않았다.

새 TEST 두 사례는 실제 로컬 mutual TLS를 쓴다. 하나는 IO0.5초/응답3초에서 원래 처리에
0.75초 TEST 지연을 넣고 실제 request/response frame의 서로 다른 end와 단일 native 효과를 확인한다.
다른 하나는 원래 효과가 commit된 뒤 응답만 지연해 실제0.25초 응답 timeout을 만든다.
같은 handler를 drain한 다음 원래 journal을 새 Node로 재개방해 Known 결과를 읽으며 native 재실행0을 확인한다.
여기서 GPU/OS/provider 양성은 기존 TEST 포트이며 실제 클러스터 권위가 아니다.

## 최종 로컬 검증

같은4,880 추적 파일의 고정 후보에서 **4전체 파일·120수집/120실행/120통과**다.
TLS transport47·observation-reference34·service observation13·original observation frame26이다.
별도 수집/JUnit/세 단계 ID 동일·실패/오류/skip/중복/잔여 fixture PG0이다.
실패하던 종료 이력 유실/원래 Planned replay/동일 view·서명 이력 보존/실제 로컬 API raw·ACK 전송도 통과했다.
원래 source/graph 교체·인증서/권한 철회·네트워크 도중 현재성 상실 때 ACK는 보존하되 응답은 거절한다.
잘못된 frame/권위 flag·부분 요청·fork/inherited service 거절과 Unknown 원래 이력도 유지한다.

Ruff/format2·mypy 제품1·diff 검사를 통과했다. 경고3은 기존 FastAPI/Starlette deprecation2와
명시적 fork 거절 시험의 Python 경고1이며 실패/skip으로 숨기지 않았다.
전체 **35,043은 수집만/전수 실행0**·직전35,041 ID 전부 보존·신규2다.
직전78/140·재현33·단일 진단 결과는 최종120이나 원래 전수에 더하지 않는다.

## 실제 수준·보존·다음

개발 후보는 **946파일/`180021bb6977`/schema067**이다. 직전 실제 중앙은
946/`195ab52af379`/067·노드944/source8이며 이번 후보 build/공급·실제 GPU/LWS/반환/비영 정산은0이다.
실제 클러스터 조회/쓰기·host/GPU/BPF/reset/driver/reboot·Unknown/예약/Credit/source 변경0이다.
SQL001..067·uv.lock·원본11/동결 자료·역사적 원문과 보존35DB는 보존했다.
로컬 API/SQLite/새 `/tmp` PG/자기 CPU 자식과 실제 pilot을 구분한다.

원래 main `3d4c0841`의35,036 전수는 여전히 실행 중이다. 기록 시점30,005 세 단계 통과·
실패 보고24건은 최종 집계나 수용이 아니다. 같은 저장소 분리 worktree에서 이 후보를 검증하며,
main의 코드/HEAD는 원래 전수 종료/소스 감사 전까지 바꾸지 않는다.
원래 전수의 journal/cache/CRI/TLS 실패를 개별 로컬 결과로 삭제하거나 성공으로 바꾸지 않는다.

다음은 원래 전수 종료 후 모든 실패·정확 ID/소스/잔여 프로세스를 감사하고 필요한 보정을 통합하는 것이다.
새 고정 소스 전수에서는 같은 helper SHA를 새 private `/tmp`에서 실행하는 준비를 사용한다.
이어 필요한 변경의 공식 offline 공급과 P1-O3/R2 원래 native/독립 제어·적격 운영 반환,
정상 예산의 현재 사용자 GPU/LWS/관측·기존 중앙 비영 정산·다중노드→같은 설치 P2→P3/RC를 수용한다.
완료한 준비/공급을 반복 gate로 추가하거나 routine 재승인·Unknown SQL/timeout/별칭 해제·선택 확대를 하지 않는다.
첫 배포판은 아직 미완료다.
