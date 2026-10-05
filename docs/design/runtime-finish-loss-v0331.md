# v0.331 — 원래 Finish ACK 유실·drain·같은 member 재시작 검증

2026-10-05 KST, 기준 `5adf7b4` / v0.330 / DB schema062.
[검증](../evidence/runtime-finish-loss-v0331-2026-10-05.json)의 terminal/JUnit/hash를 우선한다.
이번 증분은 실패 경계의 실행 시험과 원본 회귀 재검증이다. 제품 runtime의 수정이나 CPU installer 설치,
과거 간헐 실패의 근본 원인 해결, 실제 pause/GPU/첫 팀 배포판 완료를 주장하지 않는다.

## 계약과 실행 시험

새 `test_runtime_daemon_finish_loss.py`는 원래 Go LocalSource→Python owner의 실제 로컬 seqpacket/pidfd/
record 통신을 사용한다. Finish를 받은 뒤 fixture member metadata mutex를 보유하여 **변경 없는 5초
exchange deadline**이 만료되게 한다. 테스트의 10초 coordination bound는 제품 deadline 변경이 아니다.
권한 유지/철회 두 경우 모두 source Finish 응답은 rejected이고, stop은 이미 받은 handler를 취소하지 않는다.
mutex를 놓은 뒤 해당 metadata handler는 finished를 보존하며 ACK 전송 실패를 owner 거절 계수에 반영한다.
원래 record의 bytes/inode와 begun 상태는 유지한다. owner/control/plan/native first factory/claim은 만들지 않는다.
같은 connection의 Finish 재전송은 거절되며 새로운 ACK·native 실행 시도를 만들지 않는다.

권한 유지 사례에서는 원래 listener/creator/daemon handle/member를 그대로 보유한 source worker만 재시작한다.
같은 record의 metadata CAS는 가능하지만 이미 소모된 Begin/Finish는 새 Begin을 거절한다. 이것은 같은 process/
member worker 재시작이며 **전체 manager crash/journal 복구 수용이 아니다**. fixture에 Unknown 정산이나 실제
GPU allocation 자체가 없으므로 이 시험을 Unknown 보존/물리 반환/실제 정산의 양성 증거로 올리지 않는다.

제품 current/CAS/멱등성/기존 journal·중앙 usage/release/원장/Credit/SQL은 변경하지 않는다. 새 allocator/fence/
회계/key/positive provider도 없다. source/member가 finished라는 metadata만으로 native 성공이나 반환을 추정하지 않는다.

## 진단과 정식 회귀의 구분

v0.330 최초 idle Finish 거절과 최신 enrollment 종료 error/stop 중 Finish 진입 지연은 원래 실패로 보존한다.
private Go 단계·Python exception frame 계측은 예외 문자열/credential/packet/locals를 출력하지 않는다.
실패 세 종류를 각 12회 반복한 진단 36건과 원래 순서 core 진단 250건은 각각 terminal exit0다. 별도 진단에서
모두 통과한 것은 **과거 실패가 수정됐다는 증거가 아니다**. 계측/공유 fixture Go build cache의 scheduling
영향도 배제할 수 없으므로 정식 회귀 합계에 포함하지 않는다. 최초 수집 도구 설정 오류도 제품 실패와 분리한다.

정식 실행은 Go/Python overlay 없이 원본 30파일 1,189건과 새 파일 2건을 비중복으로 수행한다. 기존 tracked
packages/scripts/tests/lock 1,117파일의 hash 및 새 시험 hash를 고정·대조한다. 최종 통과/실패는 검증 JSON의
각 terminal/JUnit을 따른다. 전체 358파일 8,669건은 **수집만**이며 전체 회귀 통과나 RC 수용은 아니다.
최종 관련31파일 수집/실행/통과는 **1,191/1,191/1,191**, 실패/오류/건너뜀0이다. 비중복250/170/232/142/395/2는
모두 terminal exit0다. 종료 후 이번 fixture pytest/새 /tmp PG/native controlfixture 잔여0·무관한 pytest 관측0/변경0다.
로컬 회귀는 기존 private devsafe Python3.12.3/development `.pth` bridge로 제품 source를 import하고 Go fixture는
고정 offline module cache·새 basetemp별 build cache를 사용한다. 수집은 `.venv` Python3.12.10이다.
이 실행 환경을 fresh wheel-only 설치나 실제 배포 증거로 올리지 않는다.
새 시험 보완 전 2건·고정 전 2건·진단을 최종 합계에 더하지 않는다. native race/paired artifact/fresh offline은
이번 재실행이 아니라 제품 source가 같은 [v0.330 증거](../evidence/runtime-pause-source-v0330-2026-10-05.json)다.

## 진행 판단과 남은 조건

근본 원인 미확정 항목을 삭제하거나 timeout/current를 낮춰 우회하지 않는다. 같은 실패가 독립 반복에서
재현되지 않는 동안 재실행만 무기한 반복하는 것도 첫 배포판의 완료 조건이 아니다. 이번 bounded 진단과
원본 회귀 결과를 기록하고, 독립적인 CPU owner/plan/installer 로컬 조립은 이어갈 수 있다. 반면 실제 설치/
RC 승인에는 기존 실패를 포함한 부하·지연·원래 manager 수명과 복구 검증이 여전히 필요하다. 관련 회귀의
최신 통과와 역사 실패의 원인 해결/실제 배포 수용을 별개로 표시한다.

다음 P1-O3는 Python CPU owner·Pod UID plan/installer를 같은 기존 등록 경로에 조립하고 원래 store image/
approved config/정확한 OCI 및 concrete CPU permission/current·독립 deadline/kernel custody를 기존 bounded
CPU dispatch/journal에 연결하는 것이다. 기본 upstream OCI를 자동 승인/rewrite하거나 GPU0/fake allocation을
만들지 않는다. 실패/응답 유실/철회/경쟁/같은 member 및 전체 manager 복구의 증거 수준을 분리한다.
GPU native allocation effect/result/Open과 부하/지연 수용 → 같은 offline의 실제 GPU/LWS 비영 정산/다중 노드/
진척·ETA/중지·drain → P2 공식 API/CLI/worker 여정 → P3 장애/upgrade/backup/restore/RPO/RTO·최종 전체 RC다.
이미 승인된 동일 대상/영향은 반복 승인하지 않으며 변경분만 원래 승인과 대조한다.

SQL001..062/uv.lock/원본11/동결45/역사 원문/원래 Go manifests를 보존한다. 보존35DB 기동·migrate0,
실제 pilot 접촉/host runtime/node/Secret/GPU/managed DB 변경0다. 로컬 DB 회귀는 새 `/tmp` PostgreSQL만 사용한다.
