# v0.701 — 타입 계약·서명 관측 재생 보정, 전수 미통과

기준 `82e70b6c42f37b432371397895a4954254875675` / DB schema062. 전체 타입 오류178건/29파일을 기존 범위·억제 변경 없이 보정했다. 원래23프로파일188 BPF 출력·8개 MRO/메서드 소유자를31개 시험으로 고정했다. TEST FD 번호 재사용·CLI 정책 시계와 V5/V6 두 번째 서명 관측의 graph 참조 누락을 보정했다. 최종 관련10선택 **244 수집/244 call 실행/244 통과·신규37·실패/오류/skip0**, source1706 전후SHA/기존1672 불변·mypy680 포함14 gate 통과다. 최신 전체676파일 **21462개는 수집만·전수 실행/통과0**이다. 이전 전수는21456 수집/16969통과/3실패, 다음 전수는21460 수집/6653통과/3실패에서 중단했다. CPU metadata/서비스 bootstrap 거절은 원인 미확정이며 단일·파일·16회 반복 통과가 원본 실패를 대신하지 않는다. 실제 제품690/수용694·새 배포/GPU/정산0·후보697 철회 유지·첫 배포판 미완료다.

## 구현과 경계

29개 생산 파일의 동적 BPF 필드·collection 원소·nullable FD·원래 trace/factory union을 명시했다. TYPE_CHECKING 전용 메서드 선언은 실제 MRO를 바꾸지 않으며 OS 오류 guard 메서드를 유지한다. cast는 기존 현재 권한·단계 검사를 지난 객체의 타입 표기이지 새 검증이나 권위가 아니다. 원래 생성 BPF 188개와 runtime MRO/메서드 소유자 8개를 보정 전 golden과 대조했다.

모듈 alias 분리 과정에서 imported_graph.validate와 graph.advances가 엇갈린 결함은 실제 전수 V6 두 사례의 UnboundLocalError로 발견됐다. V4는 기존 resource graph, V5/V6는 기존 imported graph의 validate/advances를 모두 사용한다. 새 V5 두 사례는 보정 전 함수만 독립 TEST 프로세스에서 재구성하면2실패하며 실제 보정 source에서는 통과했다. 불변 원장 replay와 중앙 usage/release·Credit 경로를 재사용하며 새 회계기를 만들지 않았다.

TEST FD fixture는 높은 FD가 열린 상황에서도 새 최소 번호를 직전 최고 반환값 뒤로 잡는다. 미등록/중복 close 거절은 그대로다. CLI fixture는 실제 시계를 쓰는 subprocess 정책만 현재UTC+1시간으로 준비한 뒤 개별 fault를 주입한다. 만료 과거/현재 거절2건을 추가했고 생산 expiry 검사는 변경하지 않았다.

## 전수 원본과 미완료 조건

초기 전수21456 수집/16972 call/16969통과/3실패, 두 번째21460 수집/6656 call/6653통과/3실패 모두 **미완주**다. 실패가 확인되어 자기 pytest에만 exact argv/cwd/uid/부모·pidfd 검증 후 SIGINT했고 coordinator를 남겨 원본 JUnit·report·종료 코드를 보존했다. 관측 만료로 재시작하지 않았다. 두 번째 실행의 setup-only3·미착수14801과 interrupted pytest session-finalization 오류도 원문에 보존한다. 이전 통과를 새 source 통과로 재사용하지 않았다.

초기 중단 뒤 추가로 기록된 RPC `[nan]` 사례는 nan fault 주입/RPC보다 먼저 OriginalSandboxService 생성에서 거절됐다. nan 검증이 잘못됐다고도, 중단 때문이라고도 추정하지 않는다. 이 bootstrap 실패의 원인도 미확정이며 최종 관련 재검증 통과가 원본을 대신하지 않는다.

독립 TEST 진단에서는 두 번째 원래 listener 생성 뒤 KeyboardInterrupt를 주입했다. 기존 constructor가 소유 listener2개를 닫고 이를 SandboxServiceError로 바꿔 같은 RPC 사례가1실패하는 경로를 확인했다. 이는 현재 코드의 제어 예외 변환 동작을 보여 주지만 과거 실패의 원인을 확정하는 증거는 아니다. 실제 신호·제품 코드 수정 없이 수행했으며244건 통과/전수 수와 합산하지 않는다. 다음 bootstrap 실패/정리/제어 예외 계약 시험에서 별도로 다룬다.

CPU `test_CPU_source_assertion_unwind_finishes_metadata_before_original_owner_drain[publish]`의 rejected=True 원인은 아직 미확정이다. 동일 단일·파일30건과 동일 사례16회 반복은 통과했지만 원본 실패를 해소하지 않는다. 반복16회는 고유 시험1개다. 첫 중복 nodeid 선택은 실제1개로 합쳐졌으므로16회라고 세지 않는다. 원래 prefix 진단은 독립 V6 결함을 보정하기 위해18개 통과 중 중단한 부분 자료이며 완주·재현 성공이 아니다. 다음 실패에서 기존 bounded owner.diagnostic이 assertion에 보이게 TEST만 보강했다. 제품의 current/수명/5초 제한을 변경하지 않았다.

현재 보정 source에서 원래 앞선8파일 순서의 별도 진단도 착수했다. source handler와 listener worker의 예외 문맥만 읽고 같은 예외를 그대로 재발생시킨다. 이 진단의 완료 결과는 이번244건에 포함하지 않으며, mutable log를 닫힌 SHA 참조에 넣지 않는다.

긴 관련 회귀 중 자기 pytest의 스택을 읽으려 했으나 개발 호스트의 ptrace 제한으로 attach하지 못했다. 스택 수집 성공이나 시험 중단으로 보고하지 않는다. root 재시도·ptrace 정책 변경·코드 주입 없이 원래 시험을 유지했다.

최종244개 관련 회귀는 BPF/MRO·FD·CLI·CPU source 전체 파일·V4/V5/V6 signed capture·이전 실패/중단 경계를 포함한다. collection/report/JUnit ID가 일치한다. 전수 수집에서 프로세스마다 달라지는 source-proven UUID4 display11행만 대조하고 원래 worker/report/JUnit raw ID는 그대로 보존했다. 이 매핑은 runtime 신원이나 결과의 정규화가 아니다. 최신21462 수집을 전수 실행/통과로 보고하지 않는다.

## 실제 수용·보존

LOCAL/TEST와 새 `/tmp` PostgreSQL만 사용했다. 보존35DB·실제 DB·host/GPU·배포·source 공급·회계 변경0이다. SQL001..062·uv.lock·원본11·동결45·native·역사 서명/원문·기존 dump와 후보697 산출물을 보존했다. 기존 물리 fact issuer/권한·CAS·멱등성·불변 이력·원자 회계·감사 경계를 낮추지 않았다. Unknown180·예약·Credit·slot·oldGap은 건드리지 않았다. 내부 source/선택 진단 전달 요청은 미응답이며 거절된 전송은 재시도·우회하지 않았다.

검증 상세와 SHA 참조는 [증거](../evidence/type-contract-replay-repair-v0701-2026-10-17.json)에 있다. 전수 미통과 상태로 후보를 빌드·재표기·승격하지 않았다.

## 닫힌 최종 검토

실제 review process exit0·10개 검토 관문 통과·source1706 SHA 동일·변경44경로와 원래 guard/보존 자료·기존237개 및 이번169개 private SHA 참조를 확인했다. 비밀 패턴 검사도 통과했다. 검토 원문은 증거의 closed_review에 기록한다. 이는 전체 회귀·실제 GPU·중앙 정산·첫 배포판 완료 판정이 아니다.

다음 **CI/P1-O3:** 원래 CPU metadata/서비스 bootstrap 거절의 순서·문맥/단계 진단과 원인 보정→고정 source 전수 완주를 우선한다. 전수 통과 전 새 후보를 승격하지 않는다. 대기 중인 전달 범위와 같은 build exporter/peer/core hook·전체 inventory/독립 current/end/fence/host FD-VMA→같은 실제 user GPU/S1/raw/archive/headACK/current→기존 중앙 비영 usage/원장/Credit→지원 다중노드/진척·ETA/중지·drain→같은P2 사용자 여정/복구→P3/RC가 남는다. 완료한 OS/설치를 반복하거나 oldGap/Unknown을 소급 해제하지 않는다.
