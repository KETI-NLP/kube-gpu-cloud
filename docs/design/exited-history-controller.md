# 원래 mode41 종료 원문의 인증된 제어 명령

2026-10-25 · v0.829 후속 / schema064 · 기준 `9b48bec3`.
[검증 기록](../evidence/exited-history-controller-2026-10-25.json) · [직전 원래 pidfd 종료 보존](exited-client-storage-retention.md).

## 필요한 실행 연결

공식 설치는 선택된 관측을 Open 뒤·Create 전에 arm하고 source/outbox를 결속하지만,
직전 종료 수집 함수는 원래 actor의 내부 호출용이었다. 기존 private controller
프로토콜에 `rm-history-finish-exited`를 연결해, 원래 실행 객체를 유지하는 운영자가
명시적으로 Raw 수집·계획 종료·내구 복사를 요청할 수 있게 했다.

새 source·센서/mode·Raw wire·journal·키·SQL·회계기·physical selector는 없다.
새 listener/credential을 생성하거나 현재907 설치물을 변경하지 않았다. 이 private
API 구현과 실제 daemon/listener·클러스터 수용은 별개다. 모든 사용자 작업이나
state/Delete/Owned 복구에 새 관측 조건을 강제하지 않는다.

## API와 현재 권한

이미 배치가 소유한 원래 `GPUNode`의 `RuntimeControlServer`와 기존
`RuntimeControlClient.dispatch`를 사용한다. 요청은 기존 세 필드뿐이다.

```json
{"operation":"rm-history-finish-exited","target_sha256":"<원래 SHA256>","custody_sha256":"<원래 SHA256>"}
```

위 placeholder는 설명용이며 실제 validator가 받는 해시가 아니다. 경로·provider·
source/key/epoch·FD/PID·timeout·grant flag를 요청으로 선택하지 못한다. 기존 TLS1.3
상호 인증·정확한 server DER pin·현재 peer/target/custody/operation 인가와 원래 lease를
유지한다. 기본 IO10초·request1024/response65536 한도는 바꾸지 않았다.

제어 서버가 원래 issuer의 metadata 잠금 **뒤에** journal lease를 얻도록 순서를
맞췄다. 기존 순서는 controller가 journal을 잡고 원래 owner의 metadata를 기다리는
역전이 가능했다. 같은 lease 안에서 issuer 신원이 바뀌지 않았는지도 검사한다.
기존 Original owner·현재 user/source 권한·부트/모듈·target binding 재검사는 유지한다.

## 수집·종료·멱등 경계

`GPUNode.dispatch`는 원래 issuer·동일한 threaded capture로만 연결한다. capture는
원래 mode41 history·GSP recorder·미리 결속된 observer relay의 구체 type/slot/pin을
검사한다. 관측 미선택·잘못된 binding/config·live init이면 Read를 소비하지 않는다.
원래 pidfd 양성 Exited·보유 cgroup·Create cut/current와 기존 one-shot Read/Raw/decoder를
재사용하며, sensor를 새로 열거나 기존 holder를 복원하지 않는다.

성공한 Raw 뒤 history의 기존 Planned End/Cleanup을 기록하고 같은 relay의 **로컬
내구 copy**를 수행한다. 이 명령은 mode41 interval만 닫는다. 다른 선택 관측의
생명주기나 전체 실행·GPU·source 수용을 완료했다고 하지 않는다. 네트워크 flush나
중앙 ACK는 별도 기존 경로이며, 응답/IO timeout은 native deadline이나 반환 증거가 아니다.

응답은 target·mode·`raw_payload_sha256`·`history_closed`·`observation_copied`와 기존
일곱 false 권위 flag의 닫힌 shape다. Raw·source 자격·키·PID/주소를 내보내지 않는다.
`native_invoked=False`이고 allocation/deadline/physical/settlement/accounting/release/
execution 권위는 전부 false다. 두 상태 bool은 관측 종료/복사이지 GPU 반환이 아니다.

응답 유실 뒤 같은 원래 객체는 COMMIT된 Raw와 Planned End를 검증해 metadata만
재사용한다. 기존 Raw journal의 알려진 원문 경로를 쓰며 재표본/재arm/재해석하지 않는다.
End가 COMMIT됐고 Cleanup 응답이 불확실하면 같은 metadata만 완결한다. End가 없거나
Gap/ScopeLost이면 나중 요청으로 Planned를 보충하지 않는다. 첫 종료에서 최종 coverage가
손실돼 Gap으로 내려가면 Raw/Gap은 outbox에 복사하지만 성공 응답은 거절한다.

원래 owner/capture를 잃은 뒤 이 명령으로 채택/재부착하지 않는다. 기존 keyless outbox
복구가 보존 원문을 처리한다. 실패한 관측을 원래 native Delete의 새 전제조건으로
삼지 않으며, 독립 allocation/end/fence·Unknown/Credit/slot·중앙 회계 경계는 그대로다.

## 실제 실행한 로컬 시험

제품3·TEST3파일을 변경했다. 최종 같은4313파일 SHA에서 **130수집/130실행/130통과**
(신규30),390phase·원래 프로세스2개 exit0이다. 5개 전체 파일과 기존 사용자 API 통합
시험2개를 실행했다. 전체 프로젝트 수집·전수 실행은0이며 과거 결과를 합산하지 않았다.

신규 묶음29건은 원래 actor의 Planned 수집/동일 객체 재조회, 잘못된 입력의 Read 전
거절, 닫힌 응답/일곱 grant 거절, End COMMIT 전후 응답 유실·미기록 End 미승격,
outbox COMMIT 응답 유실, Gap/ScopeLost 보존·Owned Delete, 실제 로컬 mTLS의
controller 응답 유실/재조회와 미허용 peer 거절, API/archive/headACK·keyless 재시작과
비영 ledger/Credit hold/reservation/quota 불변, 최종 coverage 손실을 포함한다.
처음 client IO timeout과 뒤늦은 원래 결과도 같은 outcome-unavailable 경로다.

별도101건에는 기존 제어45·GPU node20·공식 observer19·실제 disposable CPU pidfd15·
기존 API 통합2가 포함된다. 새 잠금 경쟁 시험은 owner가 metadata를 보유한 상태에서도
journal을 얻을 수 있음을 확인한다. TLS/S1/SQLite/API·새 PostgreSQL은 실제 로컬이고,
GPU/OCI/cgroup/BPF 양성은 TEST다. 실제 클러스터·GPU 정산 수용이 아니다.

초기15건은14통과/1 TEST 기대값 실패였다. direct `result_valid`의 잘못된 해시가
기존 ValueError를 내는 것을 RuntimeControlError로 좁게 기대했다. TEST만 보정했고
middleware의 비밀/결과 비노출은 유지했다. 예비16통과는 최종 issuer pin/종료 reason
검사/API 시험 안정화 전 결과이며 최종130에 가산하지 않았다.

정적 Ruff check/format6파일·제품3 mypy·diff가 통과했다. 새 전용 `/tmp` PostgreSQL
session2개가 정상 종료됐고 해당 경로 잔여 postmaster.pid는0이다. 보존35DB·실제 DB·
cluster/GPU/source/BPF·설치/전환 작업은0이다. SQL001..064·uv.lock·원본11·동결45를
보존했다. collection/phase/JUnit/PID/birth/terminal·전후SHA·초기 실패·이전 실행기 pin은
`/tmp/gp-history-control.7jQ5AlaH/audit-result.json`의41참조에 결속했다.
감사 SHA는 `7f2d616faf4a6640f3bda8265352b410d4e017cdcc496da4904c31e99bd76cd3`다.
`/tmp` 기록을 영구 백업이나 RPO 수용으로 표시하지 않는다.

## 미완료와 다음 개발·시험

현재 중앙4개·Spark907은 이전에 검증된 설치물 그대로이며 이번 구현은 미배포다.
실제 listener·원래 daemon/controller의 이 명령 수용, 실제 사용자 source/epoch/holder의
실행 전 S1→종료 Raw→archive/headACK·응답 유실/재전송·재시작/current는 별도로 검증해야 한다.
완료 actual64/공급/설치/import/CAS·ALL/reset을 새 증거처럼 반복하지 않는다.

다음 필수 **P1-O3/R2**는 위 같은 실제 원래 실행의 제어/관측 수용과 적격 exact580
allocation/backing/공유·위임/지연/firmware·독립 end/fence composite다. 이 응답의
Planned/복사/해시·Exited·ACK를 physical/정산 권위로 올리지 않는다. 기존 중앙의 실제
비영 GPU/LWS 정산·지원 다중노드 → 동일 설치 P2 공식 사용자/복구 여정 → 고정
P3/RC·최종 전수 회귀는 필수 잔여다. **첫 팀 배포판은 미완료**다.
