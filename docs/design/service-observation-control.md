# 원래 GPU 서비스와 관측 제어의 객체 결속

2026-10-25 · v0.829 후속 / schema064 · 기준 `8ed62070`.
[검증 기록](../evidence/service-observation-control-2026-10-25.json) · [직전 중앙 전송](observation-controller-delivery.md).

## 구현한 연결과 남은 배치

직전 controller는 신뢰된 Node를 직접 받았다. `OriginalGPUHostService.observation_control`
은 서비스가 원래 첫 Create에서 보존한 Node로만 기존 `RuntimeControlServer`를 만든다.
호출자가 Node·CID·경로·provider를 넘기거나 원래 첫 실행을 복원/발견하게 하지 않는다.

설치가 소유한 코드의 사용 형태는 다음과 같다. 변수는 설명용이고 기본 grant는 없다.

```python
server = original_service.observation_control(context, authorize=current_controller_scope)
server.handle(accepted_connection)
```

기존 TLS1.3 context·현재 peer/target/custody/operation 인가 함수와 이미 수락한 연결은
설치가 공급·관리한다. 이번 코드는 새 listener·자격·daemon flag/command·자동 polling을
설치하지 않는다. 실제 설치의 accept/scheduler·drain 연결과 첫 Create 뒤의 실제 service
positive 수용은 남아 있다. API factory 구현을 실제 daemon/listener 배치로 표시하지 않는다.

## 원래 신원·현재성·권한

서비스의 현재 policy/port/lease 검사를 거쳐 원래 plan/assembly/member/source/control/
first authorizer/bound authorizer/issuer를 대조한다. 각 구체 type·같은 target/creation
lease·source의 member·bound permissions와 Node의 현재 reader·creator owner가 일치해야 한다.
실행 worker의 첫 Node가 없거나 연결이 불완전하면 거절하며 새 Node/source/S1을 만들지 않는다.
검증한 같은 객체 tuple과 Node를 context closure에 보존한다.

controller callback은 기존 creator metadata→journal lease 안에서 원래 graph를 다시 검사하고,
현재 외부 peer 인가를 호출한 뒤 같은 graph를 재검사한다. 기존 `observation-flush`가 네트워크
전후 인가를 호출하므로 전송 중 서비스 손실도 성공 응답을 거절한다. 이미 내구화한 Raw/ACK는
보존하며 새 source로 재서명하거나 철회 전 상태를 소급 복원하지 않는다.

이 factory는 `rm-history-finish-exited`와 `observation-flush` 두 명령만 허용한다.
Create/Start/Delete 등 다른 controller 작업은 외부 인가를 위임하거나 native 효과를 수행하기
전에 거절한다. 기존 CRI 정리 경로를 막는다는 뜻은 아니다. 관측을 state/Delete/Owned 정리의
새 전제로 만들지 않고 기존 사용자 권한/CAS/멱등성·불변 이력·원자 회계·감사를 유지한다.

callback은 service.lock/execution.lock을 얻지 않는다. 원래 creator metadata가 먼저이고,
중앙 관측 전송은 직전 구현처럼 그 잠금과 journal lease 밖에서 수행한다. 새 mutex·이력 권위는
없다. fork는 원래 서비스 PID를 metadata 잠금 전에 검사한다. 연결/worker drain은 설치 소유자의
책임이며, timeout/응답 유실이 native 취소나 반환을 증명하지 않는다.

응답·원문 wire·IO 상한은 기존 controller와 relay 계약 그대로다. ACK/Hot·ArchiveVerified·
물리 반환은 별개이며 일곱 권위 flag는 false다. 새 센서/mode·source/key·journal·SQL·
accountant·physical selector나 Unknown/Credit/slot 변경은 없다.

## 실제 실행한 로컬 검증

제품1·TEST3파일을 변경했다. 같은4319파일 SHA의 관련 **6개 전체 파일
146수집/146실행/146통과(신규14)**·438phase·원래 프로세스2개 exit0이다.
전체 프로젝트 수집·전수 실행은0이며 과거 결과를 합산하지 않았다.

신규 service control13건은 실제 로컬 mTLS/Node/S1/API를 사용하되 **host/service graph는
명시 TEST 조립**이다. 구체 class의 `__new__`/current TEST port는 실제 host/daemon/source
권위가 아니다. 같은 Node 결속·native Create 위임 전 거절, 10종 graph/current 변조,
전송 중 service current 손실 뒤 ACK 보존/응답 거절과 같은 graph 재조회, fork 선행 거절을
시험했다. 이 positive를 실제 서비스 설치 수용으로 올리지 않는다.

별도 신규1건은 기존 로컬 Go/store metadata 서비스에서 원래 첫 Create 이전의 Node 채택과
추가 listener 생성을 거절한다. 기존 worker 재시작·경쟁 설치·부분 충돌·현재성·보존을 포함한
host service20건을 실행했다. Go source/Unix metadata는 실제 로컬이며 host/kernel/GPU 양성은 TEST다.
나머지113건은 controller45·관측 전송29·GPUNode20·공식 observer19다. 기존29의 종료 Raw,
archive intent/verify/export·응답 유실/keyless 재열기·비영 hold 불변은 별도 시험 경로로 재실행했다.
새 TEST service graph와 합쳐 하나의 실제 end-to-end pilot 증거라고 하지 않는다.

첫33 수집은 call13통과·Go fixture setup20오류/exit1이었다. 기록기가 기존 Go 모듈 캐시
지정값을 지워 비어 있는 기본 cache에서 offline 조회가 거절됐다. 제품·TEST·lock은 바꾸지
않고 기존 `/tmp/gp313.SOURCE/go-mod`와 새 private build cache를 지정해 전체33을 다시 실행했다.
네트워크 off·readonly 모듈 빌드가 exit0이고 `go mod verify`도 모든 모듈 검증/exit0이다.
최초13통과는 최종146에 가산하지 않았다.

최종 새 `/tmp` PG session2개가 종료됐고 최종/초기 해당 fixture의 잔여 postmaster.pid는0이다.
Ruff check/format4파일·제품1 mypy·diff가 통과했다. 감사38참조·원래 collection/phase/JUnit/
log/exit·전후 전체 SHA는 검증 JSON에 연결했다. 감사 SHA는
`a477920b75e84b23a6b3267f0d129d5c00f935e75754a1ebd405996034f82008`다.
SQL001..064·uv.lock·원본11·동결45를 보존했고 보존35DB 접근은0이다.
실제 cluster/GPU/source/listener·DB·설치/전환은0이며 기존907 설치물은 바꾸지 않았다.

## 다음 필수 개발·시험

P1-O3/R2의 실제 설치에서 **같은 원래 서비스의 accept/scheduler·TLS/current-peer 인가와
보존 첫 Node lifetime**을 연결하고 같은 user/source/S1의 종료 Raw→archive/headACK·
유실/재전송·재시작/current를 수용해야 한다. 적격 exact580 allocation/backing/공유·위임/
지연/firmware·독립 end/fence composite도 남는다. 관측 제어나 TEST graph·ACK로 대체하지 않는다.

이어 기존 중앙 실제 비영GPU/LWS 정산·지원 다중노드 학습/추론→동일P2 공식 offline/
TLS/분리역할·API/CLI/worker 사용자 여정/복구→고정 P3/RC·최종 전체 회귀다.
완료 actual64·같은 공급/반입/CAS·ALL/reset을 상징적 진척으로 반복하거나 새 source/project로
과거 Gap/Unknown/Credit/slot을 우회하지 않는다. **첫 팀 배포판은 미완료**다.
