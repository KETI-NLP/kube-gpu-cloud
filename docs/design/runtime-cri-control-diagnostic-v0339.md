# v0.339 — 원래 CRI control의 닫힌 실패 단계 진단

2026-10-06 KST, 기준 `6f79207` / DB schema062.
[검증](../evidence/runtime-cri-control-diagnostic-v0339-2026-10-06.json)을 함께 확인한다.

## 목적과 구현

v0.338 고정 회귀에서 기존 CPU source의 early-exit Go Finish가 `finished-denied`가 아닌 `error`로 끝났다.
단독 재시험은 통과했지만 원인은 해결되지 않았다. 기존 generic error만으로는 current/origin/ACK 단계의
실패를 구분할 수 없었다. 실제 실패 재현을 좁히기 위해 원래 `PreCreateControl`에 **한 개의 local 진단**을
보존한다. 새로운 observer·endpoint·key·원장·회계·DB·native provider를 만들지 않는다.

원래 consumed session만 `ControlFailure`를 게시한다. 닫힌 단계16개와 operation/sequence·Finish 프레임 수신
여부·monotonic 경과 시간을 frozen record에 보존한다. 중첩 current는 원래 peer/first/origin/owner/thread 중
실패한 단계에서 멈추며, 정상 경로에서는 바깥 단계를 복구한다. Finish framing 수신은 ACK나 권한이 아니다.
첫 실패는 후속 untrusted request가 덮어쓰지 않는다. 새 `.diagnostic()`은 같은 프로세스에서 읽기만 하며,
PID·CID·경로·요청 원문·예외 메시지·자격을 담지 않는다. unknown operation은 `pending`으로만 기록한다.
값 없는 진단은 성공이나 native effect 없음의 증거가 아니다. output의 execution/release/settlement는 모두 false다.

prepare/check/finish의 원래 wire·권한 재검사·creator lease·kernel pidfd·scope·드레인·5초 Go deadline·예외
거절·Known/Unresolved·서명 bootstrap/dispatch 이력은 그대로다. local 진단은 불변 native history를 대체하지
않으며 durable manager-crash evidence가 아니다. 이것을 새로운 generation·재실행·timeout 취소·물리 반환/
fence·Unknown/Credit/slot 해제로 해석하지 않는다. operator가 원래 signed history와 실제 상태를 함께 확인해야 한다.

## 시험과 증거 수준

먼저 PRIVATE timing-only overlay로 같은 원래 Go CPU source 한 건을 실행했다. 통과했으며 한 실행에서
`ProcessHandle.inspect`714회·합계23.65초·최대0.076초, Finish 수신 후 handle 종료0.474초였다.
중첩 합계는 전체 경과 시간이나 모든 노드 성능이 아니며, 이 한 번의 통과는 역사 Finish 원인 해결이 아니다.
binary digest/current를 cache하거나 product deadline을 늘리지 않았다. overlay 결과는 최종 합계에 넣지 않는다.

초기 focused14/13통과/실패1은 control 이전의 기존 source Begin 거절과 TEST 정리 코드의 absent-control
dereference였다. 원래 source 실패를 가리지 않도록 TEST wrapper만 수정했고 후속 focused14는14통과했다.
이 역시 Begin의 역사적 원인 해결은 아니다. 이전 JUnit·실패 원문은 보존·최종 합계에서 제외한다.

최종 source2·관련8파일/3개 비중복 shard와 전체366파일8,969 **수집만**을 구분한다. 실제 최종 수집/실행/
통과·terminal/JUnit/log/source hash·static/fresh offline/보호/종료는 연결된 검증을 따른다.
새 시험은 실제 local Go source/Connect/kernel caller·C ELF·기존 signed journal을 사용하지만 CPU current/
native 효과 adapter·store/Pod/TLS·rootfs rename은 fixture다. original-origin/finish-ACK/origin-close를 명시
주입해 실제 Go 거절, 원래 native Create1회/이력 보존, 닫힌 값/immutable record·후속 요청 무교체를 검사한다.
새 diagnostics 통과는 실제 pause/runc/GPU/independent OS 집행·정산 또는 pilot/RC 수용이 아니다.

종료는 같은 escalated fixture host의 PID1/PID namespace를 확인한 뒤 점검한다. ordinary isolated shell은
host-wide 증거가 아니다. 무관한 프로세스는 관측만 한다. SQL001..062/uv.lock·원본11·동결45·역사 raw/
native Go/manifests43을 보존하며 actual host runtime/node/GPU/Secret/managed DB·보존35DB 변경0이다.
최종 관련 수집/실행/통과171/171/171·실패/오류/건너뜀0·88/41/42 terminal exit0며 새14는 포함한다.
Ruff/format2/mypy1·fresh offline wheel7/dependency31/console27·wheel-only10module/570payload+진단4module·
보호/문서를 확인했다. 같은 actual fixture host(PID1 systemd)의 이번 pytest/새 /tmp PG/native 잔여0·무관한
pytest 관측1/변경0이다. 전체8,969건은 수집만이며 자연 Begin/Finish 원인은 미완료다.

## 다음 필수 작업

concrete CPU native current reader의 원래 caller/daemon receipt/CID·native State·kernel cgroup/pidfd·원래
OS invocation/독립 집행 연결은 여전히 미완료다. 다음 구현의 최초 실행/실제 client lifetime·원래 manager
복구·반복 경쟁/부하 검증에서 이 진단을 함께 수집해 자연 실패의 실제 단계를 확인한다. 주입 시험을 자연
실패의 근본 원인으로 소급하지 않는다. 같은 OS metadata/ACK를 native authority로 올리지 않는다.

actual GPU allocation/effect/result/Open·사용자 LWS 비영 정산·다중 노드/진척·ETA/중지/drain → 같은 offline
P2 공식 API/CLI/worker → P3 실제 장애/upgrade/backup/restore/RPO/RTO·고정 전체 RC가 필수다. 첫 배포판은 미완료다.
