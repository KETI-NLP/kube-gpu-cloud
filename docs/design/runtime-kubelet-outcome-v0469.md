# v0.469 — 원래 CRI 요청·전제조건·검증된 Owned 거절의 오류 경계

기준 `cb6e41768903d0e8815d4a3013c0026b862c3fcc`/schema062.
기존 pilot 보존·독립 신규 설치457의 P1→same P2→P3 기준을 유지한다.
이번은 로컬 source/Go 연결 구현이며 actual image/node455에는 재배포하지 않았다.
[현재 상태](status.md), [남은 티켓](../handoff/sol-development/04-remaining-work.md),
[검증](../evidence/runtime-kubelet-outcome-v0469-2026-10-09.json).

## 오류는 권위나 회수 결과가 아니다

기존 inherited kubelet pidfd/Go HTTP2/creator socketpair·원래 실행 단계·중앙 Owned reader·
native signed handler/journal을 재사용한다. 모든 실패를 transient `UNAVAILABLE`로 표기하던
경계를 다음처럼 구분한다. 새 permission/provider/source/key/store/journal/SQL/회계는 없다.

| 기존 reply status byte | gRPC 의미 | 이를 판단하는 원래 근거 |
| --- | --- | --- |
| 0 | OK | 기존 검증된 metadata/CRI 응답만; 물리·GPU 권위 아님 |
| 1 | UNAVAILABLE | 전송·현재성·native 응답 유실/검증 실패 또는 판단 불가 |
| 2 | INVALID_ARGUMENT | 원래 고정 요청/ID/image/timeout/closed wire 검증 거절 |
| 3 | FAILED_PRECONDITION | 원래 failed/retiring 또는 원래 생성 단계 순서가 맞지 않음 |
| 4 | PERMISSION_DENIED | 기존 strict 중앙 Owned 응답의 permission/ownership bool이 실제 false |

새 `runtime_kubelet_outcome.py`는 결과를 만드는 provider가 아니라 거절의 의미만 한정한다.
`runtime_kubelet_ingress.KubeletIngressError`의 기존 import 이름/기본 오류 의미1은 보존한다.
전달할 수 있는 특수 오류는 정확한 세 내부 클래스뿐이며 임의 subclass/문자열/하위 gRPC
상태를 믿지 않는다. 실패 응답에 원문·키·자격·native stderr·경로를 담지 않는다.
원래 central/native current 검사·CAS·멱등·불변 intent/result·Credit/usage/release/감사는 변경하지 않는다.

## 생성과 정리의 기존 조건을 재사용

먼저 같은 원래 transport/process/socket/response tuple·execution local pin을 검토한다.
Run/Create/Start의 failed/retiring·단계 순서는 기존 원래 stage만 본다. failed/retiring이면
새 생성/확정 metadata replay를3으로 거절한다. 순서만 틀린 정상 실행도3이며 필요한 것은
올바른 원래 순서이지 무조건 정리가 아니다. 이 구분 때문에 문구를
`RuntimeKubeletOriginalPreconditionRequired`로 고정했다. 새 상태 권위/자동 복구/재실행은 없다.

원래 confirmed tuple가 있으면 요청은 원래 확정 요청과 같아야 하고, 응답은 기존 RPC/current
검토를 거친다. 아직 confirmed가 없으면 기존 sandbox exact bytes·원래 sandbox CID에
묶인 create template·원래 관측 create CID의 start 요청만 허용한다. 잘못된 요청은2이며
새 native RPC/실패 latch를 발행하지 않는다. 후속 올바른 요청의 원래 조건은 계속 검사한다.

최초 native RPC/응답이 실패한 호출은1이다. 이후 failed가 된 같은 실행의 생성 요청은3으로
거절하며 원래 native 효과를 반복하지 않는다. 메시지 문자열을 보고 Unknown을 판단하지 않는다.
이3은 원래 signed 복구 절차를 검토할 이유일 뿐, 새 creator/admission·Unknown 해결 권한이 아니다.
Pod 종료/404/관측 누락·timeout·새 source/빈 목록으로 물리 반환이나 fence를 추론하지 않는다.

조회는 기존 `QueryScope/prepare` 전체 계약으로 closed wire·verbose·원래 ID/label/image를
검증한다. 정리는 기존 signed retained member/scope·원래 ID·Stop timeout0..60·기존
terminate/kill/delete 조합을 그대로 사용한다. original metadata 자체가 잘못됐거나 current
검토를 할 수 없으면2/4로 오인하지 않고1이다. 응답 검증 실패도 caller 오류2가 아니라1이다.

Owned 중앙 심사는 기존 `CentralRuntimePermissions._inspect`의 nonce/binding/현재성 검증된
응답만 사용한다. 두 bit 중 하나가 bool false이면4, 누락/non-bool/전송/validation 실패는1이다.
4는 native IO 전후 어느 쪽에서도 발생할 수 있어 **효과가 전혀 없었다는 증거가 아니다**.
후반 거절은 원래 durable history와 retiring을 보존한다. 원래 negative 권한을 긍정 provider로
바꾸지 않고 native AND/ownership 심사·IO 전후 검사·native journal lease는 그대로다.
중앙 outer lease를 daemon IO 동안 잡지 않는 기존 BinaryName lock 순서도 보존한다.

## Go wire와 수명

MAGIC/nonce/header25/MAX32768 및 method opcode1..15는 그대로다. 성공0/기존 거절1을 보존하고
동일 release의 Python/Go 쌍에서2..4만 추가한다. 모든 nonzero error frame은 body가 비어야 한다.
unknown status/nonce/magic/rights/truncation/oversize/error body는 transport lost를 latch하고
다시 dispatch하지 않는다. 검증된2/3/4 자체로는 transport를 잃었다고 표기하지 않는다.
오류라도 최종 context/current peer·원래 parent pidfd를 다시 검사한 뒤 반환한다.
extra unary message가 실제 확인됐고 원래 current peer/parent가 유효한 경우만2다.
unary read/transport 실패는1이며 extra message를 Python/native로 전달하지 않는다.

여전히 현재 inode/ELF hash/원래 kubelet·frontend·creator/socket FD를 사전 고정한다.
operator 승인 hash를 새로 검색하거나 현재 hash로 자동 수정하지 않는다.
새 Go는 old Python의0/1을 읽을 수 있지만 old Go는2..4를 unknown protocol로 latch할 수 있다.
혼합 버전 성공/복구 호환성은 수용하지 않는다. 지원 artifact는 같은 검증 release의 쌍이어야 하며
실제 두 architecture/effective handler 배포 확인은 다음 수용이다. 이15-method 부분 server를
node primary endpoint로 설치하거나 전역 kubelet/RKE2/containerd 전환을 하지 않았다.

## 시험 경계와 다음 필수 수용

실제 로컬 Go/HTTP2/Unix/pidfd/peer/FD·private gRPC daemon TEST child를 사용한다.
creator/services/source/native/중앙 권한 양성은 명시 TEST port이며 실제 GPU/allocation/fence 권위가 아니다.
이번 관련 시험은 PostgreSQL/API/UoW를 요구하지 않고 전용 새 /tmp PG parent를 empty로 유지한다.
보존35DB/실제 제품DB/클러스터·host 설정·실제 GPU/source/key/자격 변경·접촉0이다.
SQL001..062/uv.lock63·원본11/frozen45·native64 중 나머지62·고정 descriptor/Go manifests·역사 원문·직전 검증 private 참조를 보존한다.

초기25 pass·문구 수정 전 Go race 및 중단90 pass는 최종 결과에 합산하지 않는다.
코드 안정화 중 전제조건 문구를 수정하여 진행 중이던 이전 회귀를 명시 중단했다.
최종 시험은 안정화된 source hash로 별도 실행하며 원문/수집/실행/통과를 검증 자료에 구분한다.

최종 관련6파일335 수집/실행/통과(신규25 포함·단일 실행·fail/error/skip0·255.48초)다.
outcome25·ingress50·query54·Owned64·host execution92·stages50다.
Go race2패키지 최상위15(helper-only1)/하위20·신규 최상위1/하위7은 별도 수이며 pytest와 합산하지 않는다.
전체493파일13,305 수집만/전수 실행0·installed product 수용0이다.
Ruff/format8/mypy4/gofmt2/고정 descriptor·설계/OpenAPI/diff 검사를 실시했다.
SQL/lock63·원본11/frozen45·native64 중62/중앙 permission reader/Go manifests/descriptor·history·직전 private22을 보존 확인했다.

1. **P1-O3 다음 개발·시험:** 사전 Pod/member actual wire와 상속 launcher/caps/NNP를 연결·
   현재 primary/effective scoped handler·두 architecture artifact/CNI·NP·유실/경쟁/재시작을 시험한다.
   원래 signed 공동 복구 CLI와 이번 오류 경계는 whole-CRI/kubelet restart 수용이 아니다.
2. 같은 신규 설치의 actual GPU/source raw/head-ACK/current·철회/반환→같은 LWS 비영 기존 중앙
   정산/claim·멀티노드→same P2 full offline/API·CLI·worker 사용자/실패/복구→P3 운영/RPO/RTO/RC·전체 회귀다.

기존 pilot/Unknown/source437/S1/PVC 보존·NET_ADMIN/NET_RAW 추가 미답변/적용0·동일 기존 승인 재질문 없음이다.
완료한 설치/metadata 반복·선택 기능/목표 축소 없음이다. 첫 배포판은 아직 미완료이며 완료 날짜를 확정하지 않는다.
