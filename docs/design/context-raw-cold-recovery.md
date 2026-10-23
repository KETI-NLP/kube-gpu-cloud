# 39프레임 Raw 응답 유실·cold relay 복구 수용 — 로컬

2026-10-24 · v0.829 / schema064 · 기준 `38de10aa`.
[검증](../evidence/context-raw-cold-recovery-2026-10-24.json) ·
[신규 시험](../../tests/test_mapping_context_raw_recovery.py).

## 구현 범위와 증거 수준

기존 [통합 시험](mapping-context-s1-integration.md)은 sequence4에서 응답을 잃었다.
새39 형식에서는 Ready도 조각화되므로 이것을 첫 Raw 조각 유실이라고 부를 수 없었다.
이번에는 원래 서명된 합성 `GSPDiagnosticRaw`의 canonical SHA와 offset으로 Raw 조각을
찾는 전용 회귀 시험을 구현했다. 제품 API·outbox·archive·CLI를 그대로 사용하며 별도
복구 queue·회계기·source·서명 재생성·제품 guard 완화는 추가하지 않았다.

native39/opaque GPU 데이터는 **합성 fixture**다. HTTP·API·PostgreSQL·SQLite·archive
파일·새 CLI 프로세스는 실제 로컬 실행이다. 실제 source/S1/클러스터/GPU·독립
allocation/end/fence·사용자 LWS 정산 수용으로 승격하지 않는다. 제품897파일과 기존
산출물은 바뀌지 않아 재빌드·재설치·중앙 CAS·uncordon/복제 복구 반복0이다.

## 정확한 조각과 정상 복구

합성 fixture의 원래 서명 Raw는489297byte·60조각이며 전체 전송은67배치다.
8192byte 간격의 연속 offset·원래 길이·전체 canonical 바이트 재조립을 먼저 검증한다.
첫/중간/마지막 Raw의 sequence는 이번 입력에서 각각 **5/35/64**였다.
시험은 이 숫자로 위치를 고정하지 않고 매번 원래 Raw 해시·offset에서 계산한다.

실제 loopback HTTP POST가 Accepted/연속 head를 commit한 뒤 호출자에서 응답을
잃었다는 OSError를 주입한다. **TCP 연결을 실제 절단한 시험은 아니다.** 중앙 head는
대상까지 진행하지만 로컬 ACK는 한 조각 전에서 멈춘다. 첫/중간 조각에서는 Raw가
아직 없고 마지막 조각에서는 Raw가 있어도 End/Cleanup은 없으며 session은 Observing이다.

writer를 닫은 뒤 서명 키 없는 공식 `gpu_platform_agent.observation_outbox flush
--verify-archives`를 새 프로세스로 실행한다. public registration과 TEST bearer만
소유자 전용 파일로 전달하며 observer/native 개인 키는 쓰거나 CLI에 넘기지 않는다.
두 CLI 사례는 잃은 영수증의 GET에서 async barrier로 만나 실제 동시성을 확인한다.

첫/중간/마지막 × CLI1/2의6사례가 다음을 검증한다.

- 이미 commit된 대상 조각은 GET 영수증으로 복구하며 추가 POST0이다. 이후 조각의
  동시 중복 POST는 기존 중앙 멱등 경로가 처리하고 새 ACK 수의 합은 남은 조각 수다.
- 기존 ACK와 전체 로컬 raw/envelope 바이트가 그대로다. 전송 완료 후 모든 배치를
  archive verify/export하고 원래 native 서명·Raw payload를 재검증한다.
- 다시 cold CLI를 실행하면 delivered0·POST0이며 중앙 불변 배치/영수증이 같다.
  Raw의 모든 기존 물리/회계 권위 flag는 false다.

## 철회·archive 장애와 회계 보존

첫/마지막 Raw × source 철회/archive 일시 부재의4사례를 추가했다. 철회는 기존 관리
API/CAS 경로만 사용한다. archive 장애는 해당 새 fixture의 검증된 한 파일을 자기
임시 경로로 옮겨 재현하고 finally에서 같은 파일을 돌려놓는다.

철회된 source의 cold CLI는401, 영수증은 있지만 archive를 읽을 수 없는 경우는503으로
실패한다. 모두 ACK 진전·재업로드·quarantine0이고 기존 원문/서명/ACK·중앙 영수증이
유지된다. archive만 복구하면 같은 outbox/자격으로 재개하며 대상 조각의 POST는 여전히
한 번뿐이다. 철회된 source를 재등록하거나 새 자격으로 우회하지 않는다.

모든10사례에서 공식 fixture admission으로 비영 Credit hold를 만든 뒤 `ledger`,
`credit_holds`, `reservations`, `quota_buckets` 전체 행을 전후 비교했다. 응답 유실·부분
Raw·native End·전송 ACK·401/503 어느 것도 예약·Credit·quota를 해제하지 않았다.
사용량/물리 반환/호출 slot을 별도로 계산하는 경로는 없다.

## 실제 시험 결과와 감사

같은4187파일 SHA의 **6전체파일62수집/62실행/62통과**,186phase다. 두 원래 명령의
파일/nodeid는 겹치지 않으며 두 명령 모두 실행 전후 및 서로의 전체 SHA가 같다.

| 원래 실행 | 전체 파일 | 수집/실행/통과 | phase | JUnit 초 | 원래 exit |
| --- | ---: | ---: | ---: | ---: | ---: |
| 신규 Raw 복구(session16154/PID4128449) | 1 | 10/10/10 | 30 | 376.895 | 0 |
| 기존 호환성(session89768/PID4129104) | 5 | 52/52/52 | 156 | 227.069 | 0 |

기존52는 새 wire/기존35·37, 기존 전달3, rm-history ingest, archive/outbox 복구와
동시 ACK/영수증·witness 멱등성이다. 각 명령의 기존 deprecation 경고2개를 보존했다.
실패/오류/skip0·Ruff/format1파일·diff 통과·새 제품 mypy/전체 프로젝트 전수0이다.
이전260/324/473을 합산하거나 단일 명령62건으로 주장하지 않는다.

새 `/tmp/gpraw.RlCc1WZr` 아래 PostgreSQL 인스턴스2개는 각각 정상 종료·임시 디렉터리
제거됐고 최종 잔여0이다. 동시 실행 중 한 cohort의 종료 기록에 다른 cohort의 살아 있는
fixture가 보이는 것은 정상이며, 최종 감사에서 두 인스턴스 부재를 확인했다.
보존35DB에 접근·시작·migrate하지 않았다. SQL001..064·uv.lock·원본11·동결 자료·역사
Raw/Gap·source365·실제 Unknown/Credit/slot·설치/클러스터 변경0이다.

문서 전 감사 `/tmp/gp-context-raw-loss.9v1Dy06Z/audit-result.json` SHA
`b2e0eb11911d024ba34e6ac1af086ca274a4cf3d0d3313ef53c417c141775235`/24참조가
원래 source/collection/phase/JUnit/PID/terminal/정적 결과와 합성 outbox 최종 상태를 결속한다.

## 다음 필수 개발·시험

이 로컬 경계는 완료했으므로 같은 유실 시험이나 완료된 공급/설치를 반복하지 않는다.
**P1-O3/R2**는 적격 독립 allocation/backing/공유·위임/deferred/GSP/end/fence 생산자와
실제 원래 실행창의 같은 source/S1/Raw/archive/headACK·유실/재전송/재시작/current,
같은 사용자 LWS 비영GPU 중앙 정산·다중노드가 남는다. 별도 비장착 BPF scope 승인은
아직 미수신이며 우회0이다. 수신 후 새 HEAD/current·동일 packet으로 검증해야 하고
비장착 verifier 성공도 실제 물리 권위의 대체물이 아니다.

이후 동일 설치 P2 공식 offline/TLS/분리 역할/API·CLI·worker 여정 → P3 무결성·공동
복구/RPO-RTO·동시/in-flight·최종 전체 회귀/RC다. **첫 배포판은 미완료**다.
