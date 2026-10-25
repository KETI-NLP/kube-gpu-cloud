# 원래 관측 제어의 제한 수락·drain 수명

2026-10-25 · v0.829 후속 / schema064 · 기준 `48689099`.
[검증 기록](../evidence/observation-control-owner-2026-10-25.json) · [직전 서비스 결속](service-observation-control.md).

## 구현한 범위

기존 서비스→보존 첫 Node→mTLS 결속 다음 단계로 수락·동시성·정리 수명을 구현했다.
새 `RuntimeControlOwner`는 기존 `_ListenerOwner`의 registry/semaphore/accept/worker/
stop/drain/close 코드를 그대로 재사용한다. 공통 listener 보존 초기화만 분리했으며,
기존 Unix CRI/launch/enrollment/source의 검증·수락·정리 경로는 유지한다.

입력은 설치가 **이미 listen한 nonblocking TCP 소켓**, 기존 `RuntimeControlServer`,
1..32 정수 workers다. 새 bind/listen·socket/address discovery·자격 발급·Node/source/
journal 복원·센서/mode·SQL·회계기·physical selector는 없다. 원래 소켓의 duplicate만
보유하고 공유 OFD flag를 바꾸지 않는다. Unix 초기 경로의 path/pin/capacity 검사는 유지한다.

`OriginalGPUHostService.observation_owner`는 직전 두 관측 명령 factory와 이 수락기를 연결한다.
설치 소유 코드의 형태는 다음과 같다. listener/TLS/current scope는 이미 승인·보유한 입력이다.

```python
owner = original_service.observation_owner(
    installation_listener, tls_context, authorize=current_controller_scope, workers=4
)
try:
    owner.run(stop)
finally:
    owner.close()
# run이 원래 accepted handlers를 drain한 뒤에만 원래 service/Node를 정리한다.
```

일반 `RuntimeControlOwner`는 공급한 기존 server의 허용 범위를 따른다. 위 서비스 factory는
`rm-history-finish-exited`/`observation-flush` 두 명령만 허용한다. incoming 요청으로
server/Node/provider를 선택하거나 native Create/Delete 권한을 추가하지 않는다.

이는 소켓을 만드는 설치물이나 main daemon startup flag 추가가 아니다. 실제 설치의
원래 listener/TLS/current-peer 입력과 main lifecycle 연결·실제 first Node positive 수용은
남아 있다. TEST loopback 설치나 class factory를 실제 pilot 배치로 승격하지 않는다.

## 신원·현재성·경쟁·종료

원래 listener의 fstat 신원·family/address·listen/nonblocking 상태와 process PID,
server/Node/TLS/authorize 객체 및 target/custody를 대조한다. 같은 프로세스의 기존
registry가 동일 소켓의 경쟁 accept owner를 거절한다. 전역 하드웨어 fence가 아니며,
설치는 외부 다른 프로세스와의 FD accept 경쟁을 허용하지 않는 원래 handoff를 보유해야 한다.

idle polling은 transport 신원만 확인하고 creator/service/execution/journal 잠금을 잡거나
중앙 권한/source를 polling하지 않는다. `accept_ready`는 수락 루프 준비이지 native/GPU/
source Ready가 아니다. 매 요청의 mTLS·현재 peer/graph/Node 권한 검사와 creator→journal
순서, 잠금 밖 관측 전송은 기존 server/service 계약을 사용한다.

기존 semaphore가 accepted handlers 수를 제한한다. stop은 새 수락을 멈추고 이미 수락한
작업은 executor drain으로 기다린다. 실행 중 close/경쟁 run은 거절한다. 응답 timeout을
native deadline·취소·효과 없음으로 바꾸지 않으며 accepted 작업을 재실행하지 않는다.
handler 실패는 제한된 rejected/completed 수로만 남기고 private 예외를 출력하지 않는다.

이 로컬 worker 자리/통계는 중앙 호출 slot·quota·Credit이 아니다. handler 정리나 owner
재시작으로 Unknown/예약/hold를 해제하지 않는다. run이 끝난 같은 owner를 다시 사용해도
원래 server/Node/journal을 유지한다. close는 소유 duplicate만 닫고 원래 listener·서비스·
파일을 닫거나 unlink하지 않는다. drain/Pod 종료/404/ACK는 물리 반환·정산 증거가 아니다.

## 실제 실행한 검증

제품3·TEST2파일을 변경했다. 같은4324파일 SHA의 관련 **8개 전체 파일
210수집/210실행/210통과(신규16)**·630phase·원래 프로세스2개 exit0이다.
초기 pytest 실패는0이다. 전체 프로젝트 수집·전수 실행은0이며 과거 소스 결과는 합산하지 않는다.

신규16건은 실제 로컬 TCP/mTLS·원래 Node transport, 동일 owner 재시작/기존 native 결과,
worker 상한·accepted drain/실행 중 close 거절, 경쟁 owner/FD 누수 거절, 잘못된 capacity,
server/Node/TLS/authorize/target/PID/OFD drift 미채택, 실패 후 자리 복귀·비밀 비노출,
fork 선행 거절 및 같은 서비스의 중앙 전송을 포함한다. native/host/kernel/GPU 양성은 TEST다.
서비스 positive는 직전의 명시 TEST graph이며 실제 daemon/source 수용이 아니다.

기존194건은 controller45·서비스 결속13·Unix CRI owner29·launch owner13·daemon
enrollment30·source64다. 공용 초기화를 쓰는 네 Unix 파생 경로의 부분 실패·응답 유실·
CAS·재시작·동시성·정리·원래 source 보존을 실행했다. offline Go는 기존 잠긴 module/build
cache로 실행했고 신규 의존성·lock 갱신은 없다. 최종 새 `/tmp` PG session2개가 종료됐고
해당 fixture 잔여 postmaster.pid는0이다. Ruff check/format5파일·제품3 mypy·diff가 통과했다.

실제 환경은 별도 **읽기8명령/8 exit0**으로 확인했다. cluster/namespace/user 신원과 기존
Spark helper UID/restart3가 이전 기준과 일치했고 Spark·workstation1/2가 Kubernetes상
Ready, node GET/기존 helper exec 권한은 yes였다. 두 GPU node의 UID/boot는 같고 보고 GPU
resource는 각각1이다. 이는 point-in-time metadata일 뿐 host/module/GPU 건강이나 이후 작업의
권한 lease·물리/정산 검증이 아니다. 원격 exec·DB·Pod/RBAC/노드/source/listener·설치/전환은0이다.

감사28참조와 원래 collection/phase/JUnit/log/exit·전후 전체 SHA·metadata는 검증 JSON에
연결했다. 감사 SHA는 `fb7216cf382000768e29d9c913d1caecdcb201091bd1c17656b98e30710eda0e`다.
SQL001..064·uv.lock·원본11·동결45를 보존했고 보존35DB 접근은0이다. 기존907은 미변경이다.

## 다음 필수 개발·시험

P1-O3/R2에서 실제 같은 설치의 **승인된 원래 listener/TLS/current-peer 입력과 main daemon
lifecycle**에 이 owner를 연결하고, 같은 원래 service/first Node/user/source/S1의 종료
Raw→archive/headACK·응답 유실/재전송·재시작/current를 수용해야 한다. 적격 exact580
allocation/backing/공유·위임/지연/firmware·독립 end/fence composite는 별도 필수다.

이어 기존 중앙 실제 비영GPU/LWS 정산·지원 다중노드 학습/추론→동일P2 공식 offline/
TLS/분리역할·API/CLI/worker 사용자 여정/복구→고정 P3/RC·최종 전체 회귀다.
완료 actual64·같은 공급/반입/CAS·ALL/reset 반복이나 새 source/project로 과거
Gap/Unknown/Credit/slot을 우회하지 않는다. **첫 팀 배포판은 미완료**다.
