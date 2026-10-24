# 자식·손자 계보의 같은 S1 COMMIT·사용자·중앙 전달 회귀 — 로컬

2026-10-24 · 개발v0.829/schema064 · 기준 `1a561958731c38472f4e9df4c6c54feb56d15cdc`.
[검증](../evidence/mapping-context-child-s1-delivery-2026-10-24.json) · [현재 상태](status.md).

후속 [같은 Raw 재호출 객체 보존 보정](retained-history-object-identity.md)은 아래 시험이
확인하지 않은 capture의 재호출 후 typed 그래프 identity 혼합을 발견·보정했다.
이 TEST에는 종료 후 재호출 뒤에도 원래 VMA/context/resource 객체 관계를 유지하는 검사를
추가했다. 아래 제품 변경0/당시8+63 결과는 그 소스의 이력이며 새 보정 설치 증거가 아니다.

## 새 relay 프로세스 복구 후속 — 2026-10-24

[프로세스 강제종료·CLI/TLS 재개](mapping-context-relay-process-restart.md)에서 아래 같은-process outbox reopen과 구분되는 실제 exec/SIGKILL/동시 relay·철회/CA 거절을 신규6/관련71통과로 검증했다. 원래 kernel/source/S1·독립 backing/end/fence·사용자 GPU 정산은 여전히 미완료이며 제품/기존TEST/공급/설치 변경은 없다.

## 보완한 검증 공백

[기존 계보 검증](mapping-context-user-ancestry.md)은 합성 full39 자식 계보와 로컬 S1의 직접
mmap을 분리했다. S1 fixture의 joint 표가 비어 있어, 자식 계보를 **같은 COMMIT 뒤 사용자
선택과 실제 로컬 중앙 전달까지** 연결한 회귀가 없었다. [추가4지점 장착 응답](context-unarmed62-preflight.md)
대기 중 이 독립적인 로컬 공백을 보완했다. 승인 범위를 확대하거나 실제 장착을 시도하지 않았다.

새 [TEST1파일](../../tests/test_mapping_context_child_s1_delivery.py)만 추가했다. 기존 제품의
capture/actor/S1·원래 holder·Raw COMMIT·user selector·publisher/outbox·API/archive/
receipt·중앙 usage/release/원장/Credit을 사용하며 새 상태 권위·회계기·전달기를 만들지 않았다.
제품897 payload·wire/bytecode/profile·SQL/lock은 바뀌지 않아 재빌드/설치/CAS도 하지 않았다.

## 합성 입력과 실제 로컬 경로의 구분

새 자식/손자 joint 표는 TEST VM에서 생성한 불변 ordinal bytes다. fake native sample의
**Read/서명/Raw COMMIT 전**에만 넣는다. 이미 저장된 Raw/서명·역사 Gap을 수정하거나 다른
decode의 객체를 채택하지 않는다. 같은 context mmap/typed resource·원래 Root prefix는
그대로 유지하고 Raw39frame/358992byte를 확인한다. 실제 kernel/OCI/GPU 양성 포트는 TEST다.

직접/설치 actor 두 경로에서 각각 다음4사례, 총 신규8개를 수행했다.

- 손자까지의 부모 계보가 COMMIT 뒤 같은 원래 mmap/context/ResourceLink 객체를 가리킨다.
  원래 사용자 종료 후 알려진 Raw/뷰는 재샘플링 없이 같고 signed journal도 불변이다.
- 사용자 selector 안에서 holder를 잃으면 이미 COMMIT한 자식 Raw·Gap·소유 정리는 남지만
  `last_user_task_view`는 발행되지 않는다. 물리/정산/전체 FD-VMA flag는 false다.
- 존재하지 않는 mmap64 부모를 가리킨 자식 표는 COMMIT 뒤 해석에서 거절된다. 잘못된 bytes도
  원문과 같게 보존하며 부모를 추정하거나 Raw를 고쳐 성공으로 만들지 않는다.
- 같은 실제 로컬 S1 bundle에서 publisher를 전향적으로 결속하고 자식 Raw의 해시로 **중간
  Raw 조각**을 선택했다. 로컬 API COMMIT 후 응답을 유실시키고, incomplete prefix에 Raw가
  없음을 확인했다. outbox를 닫아 같은 process에서 `existing_only=True`/private_key=None으로
  재개해 원래 receipt를 조회하며 그 조각을 다시 POST하지 않는다. 모든 GSP 조각의 archive
  verify/export→재조립 Raw·Planned End·원래 journal을 대조하고 비영 Credit hold·예약·quota·
  원장이 불변임을 확인했다. Planned End를 물리 반환·fence로 해석하지 않는다.

API는 **in-process TestClient**다. 이번에 새 network HTTP/TLS·cold relay OS process·
실제 source 재시작을 수용했다고 하지 않는다. keyless outbox는 같은 process의 새 객체이며
원래 소유자의 signing key가 process 전체에서 제거됐다는 뜻이 아니다. 복구 Raw의 별도
순수 decoder도 자기 내부의 원래 부모 참조를 재구성할 뿐 실행/물리 권위를 복구하지 않는다.
관련 기존 회귀의 두 cold decoder process/동시 독자도 이 로컬 API 재개와 구분한다.

## 실제 시험·정적·감사

안정된 같은4215파일 SHA에서 서로 겹치지 않는 두 원래 pytest를 수용했다.

| 실행 | 전체파일 | 수집/실행/통과 | phase | JUnit | 원래 session/PID |
| --- | ---: | --- | ---: | --- | --- |
| 신규 S1 자식 | 1 | 8/8/8 | 24 | 537.240초 | 84724/103137 |
| 기존 계보/원문/전달 | 4 | 63/63/63 | 189 | 87.232초 | 30000/104217 |

합계 **5전체파일71수집/71실행/71통과(신규8)**·213phase·nodeid 중복0·각 pytest/driver
exit0·실패/오류/skip0·경고 각2다. 후보로 시작한 신규8은 코드 변경 없이 그대로 통과했고
같은 source의 최종 증거로 수용했다. 단일 명령71이나 과거63/324/351 합산으로 표시하지 않는다.
각 실행의 새 `/tmp/gpc.*` PostgreSQL session fixture1개, 총2개는 정상 teardown돼 fixture
디렉터리/pidfile 잔여0이다. 실제 S1/원문/outbox의 로컬 SQLite와 격리 API/PG/archive를
사용했으며 보존35DB·실제 cluster/host/GPU/source365 키/원문 접근·Unknown 쓰기0이다.

Ruff check/format-check·diff3명령 exit0·source 불변이다. 제품 수정/새mypy/전체 프로젝트
수집·실행/새 실제 DB149 조회0이다. 감사
`/tmp/gp-context-children.rJ8SCGQn/audit-result.json` SHA
`f13b5aabce9901567efd6cf0191f5ac89f903bd8d88bd906ee28a8c8a08e31ae`/33참조가
원래 source/phase/JUnit/terminal·정적 결과·직전 읽기 경계를 결속한다.
SQL001..064/uv.lock/원본11/동결45·역사 Raw/Gap·Unknown/Credit/slot은 보존한다.

## 다음 개발·시험과 종료 조건

추가 setter/resolver4지점을 포함한 공개4425byte/SHA b013debe의45초 unarmed62 응답은
아직 미수신·실제시도0이다. 응답 후 새HEAD/current/UID/boot·완료parent/Secret·같은 정확한
설치/코드로 단회 검증한다. 새 TEST1파일은 제품 payload를 바꾸지 않으므로 공급/CAS를
반복할 이유가 아니다. 완료 사전검사/옛58/비장착/설치/CAS를 대기 실적으로 반복하지 않는다.

실제 원래 사용자/source/epoch/holder 실행창·S1/Raw COMMIT/archive/headACK·유실/재전송/
재시작/current, 적격 독립 allocation/backing/공유·위임/deferred/GSP/end/fence와 비영GPU
중앙정산/다중노드는 계속 필수다. 이어 동일P2 공식사용자여정/제한자격/복구→P3 실제무결성/
공동복구/RPO-RTO/동시·in-flight/최종전수/RC다. 새tenant/source/SQL/timeout으로 Unknown을
우회하지 않으며 선택 기능으로 종료조건을 늘리지 않는다. **첫 배포판 미완료**다.
