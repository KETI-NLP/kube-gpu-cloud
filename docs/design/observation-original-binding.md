# 이미 보유한 첫 Node의 관측 해시 조회

2026-10-25 · v0.829 후속 / schema064 · 기준 `f69c152e`.
[검증](../evidence/observation-original-binding-2026-10-25.json) · [직전 primary 입력/명령](observation-primary-frame.md).

## 실제 호출 경로에서 보완한 누락

직전 primary frame/원래 pipe는 종료 원문과 중앙 전송 명령을 전달하지만 caller에게 첫
Node의 `target_sha256`/`custody_sha256`를 공급하지 않았다. 두 값은 실제 첫 Create의
보유 Node에서 얻어야 하며, 임의 값·재구성한 FD·옛 receipt를 대신 사용할 수 없다.
단지 공급/설치만 반복하지 않고 이 필수 호출 연결을 구현했다.

기존 mTLS control에 `observation-reference`를 추가했다. 요청은 정확히
`{"operation":"observation-reference"}` 하나다. Node 목록·PID/FD/경로·source/provider·
target/custody selector를 받지 않는다. **이미 결속한 단일 Node의 공개 해시 조회**이며
다른 owner/Node를 찾거나 재구성/채택하는 API가 아니다. `GPUNode.dispatch`나 native/
센서·Raw 수집·outbox 전송을 호출하지 않고 journal/outbox도 바꾸지 않는다.

서버는 기존 creator metadata→동일 S1 lease 순서 안에서 원래 issuer/Node/target/custody를
대조하고 peer의 mTLS DER·현재 위임을 조회 전후 확인한다. service는 원래 plan/assembly/
member/source/first authorizer/Node를 그대로 확인한다. lifecycle은 같은 pre-Create
`CentralRuntimePermissions`/remote/CRI actor의 현재 `state` 위임을 사용한다. CA 소속만으로
허용하거나 새 권한·source·자격을 발급하지 않는다. 새 cleanup/admission gate도 없다.

응답의 닫힌 필드는 operation·두 SHA·`native_invoked=False`와 기존 권위 flags7개의
false뿐이다. key/원문/주소/경로·사용자 payload는 없다. **해시는 bearer 권한·보유 custody·
physical/fence/정산 증거가 아니다.** 후속 명령은 원래 endpoint/Node·현재 위임·요청 해시를
다시 검사하므로 오래된 조회 결과로 실행이나 반환을 허용하지 않는다.

기존 private primary의 `observation` 분기와 `OriginalInstallerPort.observation`을 그대로
사용한다. 새 listener/runner/pipe/journal/재시도 상태기는 없다. 기존 두 효과 명령에 단일
읽기만 더했고 timeout은 같은 pending 응답을 유지한다. 외부 caller는 다음처럼 연결한다.

```python
binding = port.observation({"operation": "observation-reference"})["result"]
reference = {k: binding[k] for k in ("target_sha256", "custody_sha256")}
# 실제 원래 pidfd의 양성 종료·동일 S1 등은 기존 종료 명령이 별도로 검사한다.
port.observation(reference | {"operation": "rm-history-finish-exited"})
port.observation(reference | {"operation": "observation-flush"})
```

이 예시는 자동 실행/재전송 절차가 아니다. 원래 pipe 응답이 pending이면 먼저 같은
`receive_pending`을 관측한다. 실패 응답·연결 유실은 effect 부재를 뜻하지 않으며, 후속
명시 호출은 기존 journal의 Known/Unresolved 계약을 따라야 한다. 옛907 설치물에 새
operation을 보내고 호환을 추정하지 않는다. 실제 수용에는 갱신한 공식 설치물이 필요하다.

## 실제 실행한 시험

문서 갱신 전 같은 **4337 source SHA**, 관련 **13개 전체 파일 362수집/362실행/362통과
(신규43)**·1086phase·원래 pytest2개 exit0이다. 신규 파일34/기존 pipe 추가9이며,
focus86·regression276을 분리 기록했다. pytest 시간은226.31/258.36초, 부모 wall은
228.0113/260.4960초, 경고는2/4건이다. 전체 프로젝트 수집·전수 실행은0이다.

닫힌 요청 selector7종·잘못된 응답12종·누락/타인/만료 인증서·조회 전/후 위임 철회·
plan/issuer/hash/first Node/bound 교체·동시4조회·응답 유실 뒤 같은 서버 명시 조회를
검증했다. 새 읽기는 Node dispatch를 막아도 성공하며 S1 bundle/outbox가 불변이다.
원래 frame이 만든 로컬 TLS→동일 Node 해시→종료 Planned Raw/local copy→응답 유실→
동일 완료 결과 재조회→중앙 ACK 연속 경로도 통과했고 재조회에서 추가 sample/Raw 변경이
없음을 확인했다. 원래 pipe의 hash/결과 변조·금지 selector·pending/실패 계약도 검증했다.

예비82통과와 중간 focus85통과/1실패·regression276통과는 별도 보존·최종 가산0이다.
최초 연속 TEST는 첫 큰 종료 호출의 즉시 성공 응답을 기대했고 불투명한
`RuntimeControlOutcomeUnavailable`로 실패했다. 당시 내부 원인은 기록하지 않았으므로
특정 timeout 원인으로 확정하지 않는다. 제품의10초 transport 한도를 바꾸지 않고 TEST를
명시 응답 유실·동일 작업 완료 관측·기록된 Planned 결과 재조회로 바꿨다. timeout을 센서
중단·재시작·해제 조건으로 쓰지 않는다. 최종 성공으로 앞선 실패를 소급 성공 처리하지 않는다.

실제 로컬 TLS/Node/S1/API/ACK를 사용했지만 긍정 root/host/kernel/GPU/종료/controller
인가 포트는 TEST다. **완전 root installer/실제 pilot/GPU 수용이 아니다.** 최종 새/tmpPG2개
종료·잔여 postmaster.pid0·Ruff check/format7파일·제품5 mypy·diff 통과다. 감사56참조가
원래 collection/phase/JUnit/PID/exit·전후 SHA와 앞선 실패를 결속한다.

## 실제 환경 읽기와 보존

2026-10-25T12:57:37Z에 기존 cluster/subject·namespace2·nodes·Spark helper·권한을
**8조회/8 exit0**으로 다시 확인했다. 세 node Ready, 기존 UID/boot/kernel/자원·helper
UID/Running/Ready/restart3·권한이 직전 기록과 같음을 대조했다. 이는 GPU/module 건강이나
후속 현재 위임을 대신하지 않는다. 실제 exec/host listener 설치/센서/GPU/source/DB/
rollout은0이며 metadata 조회 수를 pytest 수에 더하지 않는다.

SQL001..064·uv.lock·원본11·동결45와 직전 감사52참조를 검증했고 보존35DB 접근0이다.
역사 Raw/Gap·Unknown/Credit/slot 변경·timeout 해제·중복 회계기는0이며 기존907 배포본은
변경하지 않았다. 새 관측 해시 조회를 실제 allocation/end/fence로 승격하지 않는다.

## 다음 필수 개발·시험

P1-O3/R2: 갱신 공식 설치물·현재 대상/boot/권한·승인된 loopback/TLS 영향을 대조한 뒤
같은 실제 primary/daemon/첫 Node/user/source/S1에서 해시 조회→명시 종료 Raw→archive/
headACK·응답 유실/재전송·키 없는 재시작/current를 fresh actual로 수용한다. 단순 로컬
fixture나 새 source로 과거 Gap을 덮지 않는다. 적격 exact580의 완전 allocation/backing/
공유·위임/지연/firmware·독립 end/fence composite는 여전히 미수용이다.

기존 중앙 실제 비영GPU/LWS 정산·지원 다중노드 학습/추론→동일P2 공식 offline/TLS/분리
DB 역할·API/CLI/worker 여정/복구→고정P3/RC·최종 전체 회귀는 필수다. 완료 actual64/동일
공급/반입/CAS·ALL/reset을 반복하거나 Unknown을 우회하지 않는다. 첫 팀 배포판 미완료다.
