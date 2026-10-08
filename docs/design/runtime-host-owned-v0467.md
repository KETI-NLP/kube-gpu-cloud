# v0.467 — 같은 원래 CPU sandbox·GPU graph의 공동 Owned 복구

기준 `957ae7be085b3a7dcba9415cb6a77ab93a5cb5eb`/schema062.
기존 pilot 보존·독립 신규 설치457의 P1→P2→P3 기준을 유지한다.
이번 구현은 로컬 경로이며 실제 설치 image/node455에 재배포하지 않았다.
[현재 상태](status.md), [남은 티켓](../handoff/sol-development/04-remaining-work.md),
[검증](../evidence/runtime-host-owned-v0467-2026-10-09.json).

## 연결한 계약과 구현

직전 CPU 내구 참조/Owned 복구와 기존 closed `OwnedGPUHostGraph`를
`restore_owned_host`로 조합한다. 같은 S1 객체·plan·고정 snapshot·명시 승인된 현재 actor,
원래 creator/init·서명 bootstrap/receipt·journal binding/key/pin을 기존 복구기에서 검사한다.
원래 CPU member와 모든 원래 GPU member의 workload binding·group·generation·rank·boot·Pod UID·
start-before·node scope가 같아야 한다. CID는 역할별로 달라야 하며 GPU CID 중복도 거절한다.
서명 자체가 유효한 별개의 원래 실행도 섞지 않는다. 원문 재서명/검색/새 해시 캡처/
legacy adoption·새 creator·새 source/admission·대체 journal·새 회계는 없다.

GPU graph의 원래 dispatch flocks와 CPU 원래 flock 모두를 얻거나 session을 전혀 반환하지 않는다.
CPU 복구/관계/권한 검사가 실패하면 부분 복구한 GPU와 CPU reader/runtime를 닫는다.
다른 살아 있는 owner의 flock이나 빌린 S1은 닫지 않는다. context 종료는 정리 효과가 아니다.
기존 graph의 unwind가 다시 표기하는 오류도 외부에는 경로/원문을 담지 않는
`RuntimeHostOwnedRecoveryRejected`로 한정한다. 원래 별도 GPU/CPU API 계약은 보존한다.

`OwnedHostRecovery.cleanup()`은 기존 `cleanup_apps`를 재사용하여 GPU 앱을 먼저 정리한다.
GPU 앱 prerequisites가 모두 Known인 뒤 CPU의 원래 timer/helper→kill/delete→anchor를 정리한다.
원래 대응 intent가 없는 효과는 발행하지 않는다. CPU의 stop은 기존 signed invocation과
`SandboxRuntimeHandler.stop_deadline`을 그대로 사용하며 새 deadline 설치는 허용하지 않는다.
공동 순서는 기존 borrower→GPU root→CPU reentrant lease다. 새 lock/store는 만들지 않는다.

각 GPU 효과 전후 전체 GPU 현재 권한과 CPU Owned state 권한을 검토한다.
각 CPU 효과 전후 전체 GPU state 권한과 CPU의 정확한 해당 operation 권한을 검토한다.
기존 중앙 AND/native reader·handler/dispatch journal이 현재성·Owned mask·멱등·불변 intent/result를
집행한다. 중앙 point-in-time 검토를 분산 락이나 물리 집행의 증거로 바꾸지 않는다.
생성 권한/source/grant는 Owned 정리에 다시 요구하지 않는다. 새 긍정 permission provider도 없다.

권한 철회·부분 실패·ACK 유실은 이후 단계를 멈추고 이미 기록한 원래 receipt를 보존한다.
재시작은 Known 효과를 재발행하지 않는다. receipt 없는 원래 stop/Create 등 Unknown은 그대로다.
GPU Unknown이 남으면 CPU 단계로 가지 않는다. CPU Unknown Create가 kill/delete 뒤에도 남으면
전체 정리 완료는 false다. timeout·SQL·Pod 종료·404·관측 누락으로 해결하지 않는다.
반환 값은 original 앱 정리 기록만 뜻한다. parent-stop·root-detach·physical-return·settlement는
항상 false이며 중앙 usage/release·원장·Credit·claim 회수 경로를 대신하지 않는다.

## 시험 경계

신규 시험은 같은 S1에 cutoff 전 CPU 원래 참조와 GPU closed inventory를 각각 최초 게시한다.
두 원래 signed bootstrap/source receipt·실제 SQLite/hash chain/flocks·무해 ELF를 사용한다.
별개 유효 원래 binding/group/generation/Pod/start-before의 혼합 거절·공동 정리 순서·
borrower·현재 권한 철회·양쪽 durable ACK 유실/Unknown stop·원래 Unknown Create·
8-thread 경쟁·actor/context 재시작·CPU flock 충돌 뒤 부분 GPU 해제를 시험한다.
신규 권한 HTTP 응답·root/OS/PID1/BPF/kernel/native host positive는 명시 TEST다.
관련 직전 CPU 회귀는 새 `/tmp` PG/API/UoW 중앙 경로를 포함하지만 실제 GPU 수용은 아니다.
보존35DB는 접촉하지 않는다. SQL001..062·uv.lock·원본11/동결45·원래 native/역사 원문·
직전 검증 private 참조는 보존 검사로 대조한다.

초기 fixture는 CPU permission 응답 종류 및 공동 TEST OS port 연결이 빠져 실패했다.
이 중 CPU stop adapter 누락으로 로컬 기본 systemctl 경로가 선택되고 TEST unit stop이 실패했다.
명령 실행 여부를 별도 계측하지 않았으므로 이 진단을 host command0으로 보고하지 않는다.
정리 receipt는 Known으로 되지 않았으며 actual 설치/GPU 수용으로 계산하지 않는다.
최종 시험은 CPU·GPU 모두 명시 TEST OS effect port를 사용한다. 제품 권한/namespace/pin 검사를
낮추지 않았으며 초기 오류/진단은 최종 통과 수에 합산하지 않고 원문을 별도 보존한다.
최종 관련5파일119 수집/실행/통과(신규23 포함)·단일 실행·881.09초·fail/error/skip0이다.
GPU graph29·GPU cleanup20·CPU host reference28·CPU S1 journal19·신규 공동 복구23이다.
별도 확장15pass/8deselect·초기9pass·보정 전9pass/1fail·초기 fixture/진단은 최종 수에 미가산이다.
전체491파일13,257는 수집만/실행0·installed product 수용0이다.
Ruff/format4/mypy3/고정 CRI descriptor 통과·새 PG 종료/임시 DB 제거·전용 parent empty 확인이다.
SQL/lock63·원본11/frozen45/native64/history·직전 private50 보존은 별도 audit로 대조했다.
설계/OpenAPI/diff 결과와 실제 원문 참조 해시는 연결된 검증 자료에 기록한다.

## 다음 필수 구현·실제 수용

1. **P1-O3:** 이 공동 Owned session을 원래 승인된 복구 운영 진입점/CRI 오류 경계에 연결한다.
   새 admission 없는 Owned 종료와 사전 고정 Pod/member 실제 wire·상속 launcher/caps/NNP를
   연결·시험한다. 공동 library 복구를 실제 kubelet ingress/전체 CRI 재시작 수용으로 표시하지 않는다.
2. 확인된 primary endpoint와 scoped handler/effective runtime·두 architecture artifact/CNI·NP를
   현재 UID/boot/권한/TTL로 대조하고 영향/롤백을 한정한다. 기존 동일 승인은 재질문하지 않는다.
   NET_ADMIN/NET_RAW 추가 답변 미수신·적용0이다. 부분15-method server의 primary 설치나
   독립 namespace 승인을 전역 RKE2/kubelet/containerd 전환 승인으로 확대하지 않는다.
3. 같은 새 설치 actual GPU/source/raw/head-ACK/current·철회/반환→같은 LWS 비영 기존 중앙
   정산/claim·멀티노드→same P2 offline/API·CLI·worker/복구→P3 RPO/RTO/운영/RC·전체 회귀다.

기존 pilot/Unknown/source437/S1/PVC 보존·선택 기능·완료한 설치/빈 metadata 반복·목표 축소 없음이다.
첫 배포판은 미완료이며 실제 GPU 사용자 여정·설치/복구 수용 없이 완료 날짜를 확정하지 않는다.
